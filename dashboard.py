from collections import defaultdict
from datetime import timedelta
from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import (Transaction, FraudAlert, InvestigationCase, TelecomEvent, DeviceEvent, CredentialEvent,
                      AuditLog, Account, MuleConnection)
from ..ml import model as ml
from ..utils.common import utcnow, iso
from ..utils.serialize import txn_dict
from .deps import current_user

router = APIRouter(prefix="/api", tags=["dashboard"])
CATS = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]


def _detection(db):
    lab = db.query(Transaction).filter(Transaction.is_fraud_label == True)  # noqa: E712
    gen = db.query(Transaction).filter(Transaction.is_fraud_label == False)  # noqa: E712
    fraud_total, genuine_total = lab.count(), gen.count()
    caught = lab.filter(Transaction.risk_score >= 60).count()
    gen_hold = gen.filter(Transaction.risk_score >= 60).count()
    gen_step = gen.filter(Transaction.risk_score >= 30, Transaction.risk_score < 60).count()
    pct = lambda a, b: round(100 * a / b, 1) if b else 0.0
    return {"fraud_total": fraud_total, "fraud_caught": caught, "detection_rate": pct(caught, fraud_total),
            "genuine_total": genuine_total, "genuine_hold_block": gen_hold, "genuine_step_up": gen_step,
            "false_alert_rate": pct(gen_hold, genuine_total), "friction_rate": pct(gen_step + gen_hold, genuine_total)}


@router.get("/dashboard/stats")
def stats(db: Session = Depends(get_db), _=Depends(current_user)):
    dist = {c: n for c, n in db.query(Transaction.category, func.count()).group_by(Transaction.category).all()}
    total = sum(dist.values())
    review = (db.query(func.coalesce(func.sum(Transaction.amount), 0))
              .filter(Transaction.status.in_(["PENDING_VERIFICATION", "HELD_FOR_REVIEW", "HELD_PENDING_APPROVAL"])).scalar())
    det = _detection(db)
    m = ml.metrics()
    return {"total_transactions": total, "safe_transactions": dist.get("LOW", 0),
            "suspicious_transactions": dist.get("MEDIUM", 0) + dist.get("HIGH", 0),
            "critical_alerts": db.query(FraudAlert).filter(FraudAlert.severity == "CRITICAL").count(),
            "open_cases": db.query(InvestigationCase).filter(InvestigationCase.status != "Closed").count(),
            "amount_under_review": review, "detection_rate": det["detection_rate"],
            "risk_distribution": [{"category": c, "count": dist.get(c, 0)} for c in CATS],
            "detection": det,
            "model": {"type": m["model_type"], "roc_auc": m["roc_auc"], "recall": m["recall"], "precision": m["precision"],
                      "data": m["data"]},
            "note": "Detection rate is measured on synthetic labelled scenarios only."}


@router.get("/dashboard/activity")
def activity(db: Session = Depends(get_db), _=Depends(current_user)):
    recent = (db.query(Transaction).filter(Transaction.risk_score >= 60)
              .order_by(Transaction.timestamp.desc()).limit(8).all())
    # transaction activity by day (last 14 days)
    since = utcnow() - timedelta(days=14)
    days = defaultdict(lambda: {"total": 0, "flagged": 0, "amount": 0.0})
    for t in db.query(Transaction).filter(Transaction.timestamp >= since).all():
        d = t.timestamp.strftime("%d %b")
        days[d]["total"] += 1
        days[d]["amount"] += t.amount
        if t.risk_score >= 30:
            days[d]["flagged"] += 1
    ordered = [{"day": (since + timedelta(days=i + 1)).strftime("%d %b")} for i in range(14)]
    timeline = [{**o, **days.get(o["day"], {"total": 0, "flagged": 0, "amount": 0})} for o in ordered]
    # live feed from events, alerts and audit log
    feed = []
    for e in db.query(TelecomEvent).order_by(TelecomEvent.timestamp.desc()).limit(8):
        feed.append({"type": "SIM_SWAP", "severity": "warn", "text": f"SIM swap on {e.account_id}", "at": e.timestamp})
    for e in db.query(DeviceEvent).order_by(DeviceEvent.timestamp.desc()).limit(8):
        feed.append({"type": "NEW_DEVICE", "severity": "warn", "text": f"New device {e.device_id} on {e.account_id}", "at": e.timestamp})
    for e in db.query(CredentialEvent).order_by(CredentialEvent.timestamp.desc()).limit(8):
        feed.append({"type": "PIN_RESET", "severity": "warn", "text": f"PIN reset on {e.account_id}", "at": e.timestamp})
    for a in db.query(FraudAlert).order_by(FraudAlert.created_at.desc()).limit(10):
        label = "Mule network alert" if a.alert_type == "MULE_NETWORK" else "Fraud alert"
        feed.append({"type": "ALERT", "severity": "critical" if a.severity == "CRITICAL" else "high",
                     "text": f"{label} {a.alert_id}: score {a.risk_score:.0f} ({a.severity})", "at": a.created_at})
    feed.sort(key=lambda x: x["at"], reverse=True)
    feed = [{**f, "at": iso(f["at"])} for f in feed[:20]]
    return {"recent_suspicious": [txn_dict(t) for t in recent], "timeline": timeline, "feed": feed}


@router.get("/analytics/risk-distribution")
def risk_distribution(db: Session = Depends(get_db), _=Depends(current_user)):
    dist = {c: n for c, n in db.query(Transaction.category, func.count()).group_by(Transaction.category).all()}
    amt = {c: float(s) for c, s in db.query(Transaction.category, func.sum(Transaction.amount)).group_by(Transaction.category).all()}
    bins = defaultdict(int)
    for (s,) in db.query(Transaction.risk_score).all():
        bins[min(int(s // 10) * 10, 90)] += 1
    return {"categories": [{"category": c, "count": dist.get(c, 0), "amount": round(amt.get(c, 0))} for c in CATS],
            "histogram": [{"range": f"{b}-{b + 9}", "count": bins.get(b, 0)} for b in range(0, 100, 10)]}


@router.get("/analytics/overview")
def overview(db: Session = Depends(get_db), _=Depends(current_user)):
    flagged = db.query(Transaction).filter(Transaction.risk_score >= 60).all()
    since = utcnow() - timedelta(days=28)
    weeks = defaultdict(lambda: {"alerts": 0, "amount": 0.0})
    for t in flagged:
        if t.timestamp >= since:
            wk = f"Wk {(t.timestamp - since).days // 7 + 1}"
            weeks[wk]["alerts"] += 1
            weeks[wk]["amount"] += t.amount
    trends = [{"week": f"Wk {i}", **weeks.get(f"Wk {i}", {"alerts": 0, "amount": 0})} for i in range(1, 5)]
    bands = [("< 10k", 0, 10000), ("10k-50k", 10000, 50000), ("50k-100k", 50000, 100000), ("> 100k", 100000, 1e12)]
    amount_bands = [{"band": n, "count": sum(1 for t in flagged if lo <= t.amount < hi),
                     "amount": round(sum(t.amount for t in flagged if lo <= t.amount < hi))} for n, lo, hi in bands]
    reasons = defaultdict(int)
    for t in db.query(Transaction).filter(Transaction.risk_score >= 30).all():
        for f in (t.explanation or {}).get("factors", []):
            if f["points"] > 0:
                reasons[f["name"]] += 1
    top_reasons = sorted(({"reason": k, "count": v} for k, v in reasons.items()), key=lambda x: -x["count"])[:8]
    conns = db.query(MuleConnection).all()
    mule_stats = {"networks": len({c.network_id for c in conns}),
                  "mule_accounts": db.query(Account).filter(Account.detected_role == "mule").count(),
                  "cashout_accounts": db.query(Account).filter(Account.detected_role == "cashout").count(),
                  "suspicious_accounts": db.query(Account).filter(Account.detected_role == "suspicious").count(),
                  "victim_accounts": db.query(Account).filter(Account.detected_role == "victim").count(),
                  "connections": len(conns), "amount_routed": round(sum(c.amount for c in conns))}
    return {"fraud_trends": trends, "amount_bands": amount_bands, "top_reasons": top_reasons, "mule_stats": mule_stats,
            "false_alerts": _detection(db), "model_metrics": ml.metrics(),
            "disclaimer": "All figures come from synthetic data and a model trained on synthetic data."}
