"""Risk engine: rule score + XGBoost probability, blended transparently, with explanations."""
import math
from ..models import Account, Transaction, FraudAlert, InvestigationCase
from ..ml.features import extract, LABELS
from ..ml import model as ml
from ..utils.common import (utcnow, category_for, ACTION_FOR, ACTION_TEXT, STATUS_FOR_ACTION)

RULE_WEIGHT, ML_WEIGHT = 0.6, 0.4
POINTS = {"sim_swap_recent": 30, "new_device": 25, "pin_reset_recent": 20, "amount": 15,
          "new_payee": 10, "unusual_location": 8, "velocity_24h": 7, "mule_connection": 25}


class EngineError(Exception):
    def __init__(self, msg, status=400):
        super().__init__(msg)
        self.status = status


def _get_account(db, account_id, label):
    acc = db.query(Account).filter(Account.account_id == account_id).first()
    if not acc:
        raise EngineError(f"{label} account '{account_id}' was not found. Use an ID from the account list.", 404)
    return acc


def rule_factors(f: dict, sig: dict):
    out = []

    def add(key, name, pts, detail, source):
        if pts > 0:
            out.append({"key": key, "name": name, "points": round(pts, 1), "detail": detail, "source": source})

    if f["sim_swap_recent"]:
        mins = sig.get("sim_minutes_ago")
        add("sim_swap_recent", "Recent SIM swap", POINTS["sim_swap_recent"],
            f"SIM swap {mins} min before the transfer" if mins is not None else "SIM swap reported for this account", "Telecom")
    if f["new_device"] == 1.0:
        add("new_device", "New / unrecognised device", POINTS["new_device"], "Device not in the account's trusted list", "Device")
    if f["pin_reset_recent"]:
        mins = sig.get("pin_minutes_ago")
        add("pin_reset_recent", "Recent PIN reset", POINTS["pin_reset_recent"],
            f"PIN reset {mins} min before the transfer" if mins is not None else "PIN / credential reset reported", "Identity")
    r = f["amount_ratio"]
    if not math.isnan(r) and r >= 1.5:
        pts = POINTS["amount"] if r >= 4 else (10 if r >= 2.5 else 5)
        add("amount", "Unusual transaction amount", pts, f"{r:.1f}x the user's usual amount", "Banking")
    if f["new_payee"]:
        add("new_payee", "New payee", POINTS["new_payee"], "First transfer to this receiver", "Banking")
    if f["unusual_location"] == 1.0:
        add("unusual_location", "Unusual location", POINTS["unusual_location"], "Location differs from the account's home city", "Banking")
    v = f["velocity_24h"]
    if v >= 3:
        add("velocity_24h", "High transaction velocity", POINTS["velocity_24h"] if v >= 5 else 4,
            f"{int(v)} transfers in the previous 24h", "Banking")
    if f["mule_connection"]:
        add("mule_connection", "Receiver linked to mule network", POINTS["mule_connection"],
            "Receiver flagged by NetworkX graph analysis", "Network")
    return out


def score_transaction(db, p: dict, at=None):
    at = at or utcnow()
    sender = _get_account(db, p["sender_id"], "Sender")
    receiver = _get_account(db, p["receiver_id"], "Receiver")
    feats, sig = extract(db, sender, receiver, p, at)
    factors = rule_factors(feats, sig)
    raw = sum(x["points"] for x in factors)
    rule = min(100.0, raw)
    prob, ml_factors = ml.predict(feats)
    blended = RULE_WEIGHT * rule + ML_WEIGHT * prob * 100
    discount = 0.0
    # Behavioural-baseline check: protects genuine users who match their own history
    r = feats["amount_ratio"]
    if (not feats["sim_swap_recent"] and not feats["pin_reset_recent"] and not feats["mule_connection"]
            and feats["new_device"] != 1.0 and feats["unusual_location"] != 1.0 and (math.isnan(r) or r <= 2.0)):
        discount = blended * 0.4
        factors.append({"key": "baseline_match", "name": "Matches user's normal behaviour", "points": -round(discount * 1.0, 1),
                        "detail": "Trusted device, home city and typical amount reduce the score", "source": "Baseline"})
    final = round(max(0.0, min(100.0, blended - discount)))
    cat = category_for(final)
    action = ACTION_FOR[cat]
    positives = sorted([x for x in factors if x["points"] > 0], key=lambda x: -x["points"])
    summary = [f"{x['name']}: {x['detail']}" for x in positives]
    summary += [f"Model: {m['label']} raised the fraud probability" for m in ml_factors[:2]]
    if not summary:
        summary = ["No risk signals; behaviour consistent with the user's history"]
    clean = {k: (None if isinstance(v, float) and math.isnan(v) else v) for k, v in feats.items()}
    return {
        "risk_score": final, "rule_score": round(rule, 1), "rule_raw": round(raw, 1), "ml_score": round(prob * 100, 1),
        "category": cat, "action": action, "action_description": ACTION_TEXT[action],
        "status": STATUS_FOR_ACTION[action], "factors": factors, "ml_factors": ml_factors, "summary": summary,
        "blend": {"rule_weight": RULE_WEIGHT, "ml_weight": ML_WEIGHT, "baseline_discount": round(discount, 1),
                  "formula": "score = min(100, 0.6 x rule + 0.4 x ML - baseline discount)"},
        "features": clean, "new_device": feats["new_device"] == 1.0, "at": at,
    }


def apply_result(txn: Transaction, res: dict):
    txn.risk_score, txn.rule_score, txn.ml_score = res["risk_score"], res["rule_score"], res["ml_score"]
    txn.category, txn.action, txn.status = res["category"], res["action"], res["status"]
    txn.device_status = "NEW" if res["new_device"] else "TRUSTED"
    txn.explanation = {k: res[k] for k in ("factors", "ml_factors", "summary", "blend", "features", "rule_raw")}


def connected_accounts(db, ids):
    out = list(ids)
    for aid in ids[1:2]:
        for t in db.query(Transaction).filter((Transaction.sender_id == aid) | (Transaction.receiver_id == aid)).limit(30):
            for x in (t.sender_id, t.receiver_id):
                if x not in out and len(out) < 8:
                    out.append(x)
    return out


def raise_alert_and_case(db, txn: Transaction, res: dict, status=None, created=None, alert_type="TRANSACTION"):
    """HIGH / CRITICAL transactions create an alert and an investigation case."""
    if res["risk_score"] < 60:
        return None, None
    existing = db.query(FraudAlert).filter(FraudAlert.transaction_id == txn.txn_id, FraudAlert.alert_type == alert_type).first()
    if existing:
        return existing, db.query(InvestigationCase).filter(InvestigationCase.alert_id == existing.alert_id).first()
    created = created or txn.timestamp or utcnow()
    alert = FraudAlert(alert_type=alert_type, transaction_id=txn.txn_id, account_id=txn.sender_id,
                       severity=res["category"], risk_score=res["risk_score"], reasons=res["summary"],
                       created_at=created, scenario=txn.scenario)
    db.add(alert)
    db.flush()
    alert.alert_id = f"ALR-{alert.id:05d}"
    case = InvestigationCase(transaction_id=txn.txn_id, alert_id=alert.alert_id, risk_score=res["risk_score"],
                             reasons=res["summary"], connected_accounts=connected_accounts(db, [txn.sender_id, txn.receiver_id]),
                             status=status or "New", created_at=created, updated_at=created, scenario=txn.scenario)
    db.add(case)
    db.flush()
    case.case_id = f"CASE-{case.id:04d}"
    return alert, case


def analyze_and_store(db, p: dict, persist=True, at=None, scenario=None, label=None, user_email=None):
    res = score_transaction(db, p, at)
    txn = alert = case = None
    if persist:
        txn = Transaction(sender_id=p["sender_id"], receiver_id=p["receiver_id"], amount=float(p["amount"]),
                          location=p.get("location"), device_id=p.get("device_id"), timestamp=res["at"],
                          is_fraud_label=label, scenario=scenario, txn_id="PENDING")
        apply_result(txn, res)
        db.add(txn)
        db.flush()
        txn.txn_id = f"TXN-{100000 + txn.id}"
        alert, case = raise_alert_and_case(db, txn, res)
        db.commit()
    return res, txn, alert, case
