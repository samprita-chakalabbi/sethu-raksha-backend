from .common import iso


def txn_dict(t, detail=False):
    d = {"txn_id": t.txn_id, "sender_id": t.sender_id, "receiver_id": t.receiver_id, "amount": t.amount,
         "location": t.location, "device_id": t.device_id, "device_status": t.device_status,
         "timestamp": iso(t.timestamp), "risk_score": t.risk_score, "rule_score": t.rule_score, "ml_score": t.ml_score,
         "category": t.category, "action": t.action, "status": t.status, "scenario": t.scenario}
    if detail:
        d["explanation"] = t.explanation
    return d


def alert_dict(a):
    return {"alert_id": a.alert_id, "alert_type": a.alert_type, "transaction_id": a.transaction_id,
            "account_id": a.account_id, "severity": a.severity, "risk_score": a.risk_score, "reasons": a.reasons,
            "status": a.status, "created_at": iso(a.created_at)}


def case_dict(c, notes=None):
    d = {"case_id": c.case_id, "transaction_id": c.transaction_id, "alert_id": c.alert_id, "risk_score": c.risk_score,
         "reasons": c.reasons, "connected_accounts": c.connected_accounts, "status": c.status, "decision": c.decision,
         "decision_by": c.decision_by, "assigned_to": c.assigned_to, "created_at": iso(c.created_at),
         "updated_at": iso(c.updated_at)}
    if notes is not None:
        d["notes"] = [{"author": n.author, "text": n.text, "created_at": iso(n.created_at)} for n in notes]
    return d


def result_dict(res, txn=None, alert=None, case=None):
    out = {k: v for k, v in res.items() if k not in ("at", "new_device")}
    out["analyzed_at"] = iso(res["at"])
    out["transaction_id"] = txn.txn_id if txn else None
    out["alert_id"] = alert.alert_id if alert else None
    out["case_id"] = case.case_id if case else None
    out["simulated"] = True
    out["notice"] = "Simulation only: no real transfer was executed and no real account was blocked."
    return out
