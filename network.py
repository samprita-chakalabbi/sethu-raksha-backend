from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Account, Transaction, FraudAlert, TelecomEvent, DeviceEvent, CredentialEvent
from ..graph.analysis import analyze
from ..utils.serialize import txn_dict, iso
from .deps import current_user

router = APIRouter(prefix="/api/network", tags=["network"])


@router.get("/graph")
def graph(role: str = "", network_id: str = "", include_genuine: bool = False,
          db: Session = Depends(get_db), _=Depends(current_user)):
    res = analyze(db)
    G, roles, cent, stats = res["graph"], res["roles"], res["centrality"], res["stats"]
    accounts = {a.account_id: a for a in db.query(Account).all()}
    nets = res["networks"]
    keep = {n for n, r in roles.items()}
    if network_id:
        net = next((n for n in nets if n["network_id"] == network_id), None)
        keep = set(net["victims"] + net["mules"] + [net["cashout"]]) if net else set()
    if include_genuine and not network_id:
        for n in list(keep):
            keep.update(G.successors(n))
            keep.update(G.predecessors(n))
    wanted = {r.strip() for r in role.split(",") if r.strip()}
    nodes = []
    for n in keep:
        r = roles.get(n, "genuine")
        if wanted and r not in wanted:
            continue
        a = accounts.get(n)
        nodes.append({"id": n, "label": n, "role": r, "alias": a.alias if a else n,
                      "in_amount": round(stats[n]["in_amt"]) if n in stats else 0,
                      "out_amount": round(stats[n]["out_amt"]) if n in stats else 0,
                      "degree": G.degree(n) if n in G else 0, "centrality": round(cent.get(n, 0), 4)})
    ids = {n["id"] for n in nodes}
    edges = [{"id": f"{u}>{v}", "source": u, "target": v, "amount": round(d["amount"]), "count": d["count"]}
             for u, v, d in G.edges(data=True) if u in ids and v in ids]
    counts = {}
    for n in nodes:
        counts[n["role"]] = counts.get(n["role"], 0) + 1
    return {"nodes": nodes, "edges": edges,
            "networks": [{k: v for k, v in n.items() if k != "edges"} for n in nets],
            "stats": {"role_counts": counts, "networks": len(nets), "total_accounts": len(accounts),
                      "mule_accounts": sum(1 for r in roles.values() if r == "mule"),
                      "cashout_accounts": sum(1 for r in roles.values() if r == "cashout"),
                      "amount_routed": round(sum(n["total_amount"] for n in nets))}}


@router.get("/accounts/{account_id}")
def account_detail(account_id: str, db: Session = Depends(get_db), _=Depends(current_user)):
    a = db.query(Account).filter(Account.account_id == account_id).first()
    if not a:
        raise HTTPException(404, f"Account {account_id} not found.")
    txns = (db.query(Transaction).filter((Transaction.sender_id == account_id) | (Transaction.receiver_id == account_id))
            .order_by(Transaction.timestamp.desc()).limit(25).all())
    alerts = db.query(FraudAlert).filter(FraudAlert.account_id == account_id).count()
    sent = sum(t.amount for t in txns if t.sender_id == account_id)
    recv = sum(t.amount for t in txns if t.receiver_id == account_id)
    return {"account_id": a.account_id, "alias": a.alias, "role": a.detected_role, "home_city": a.home_city,
            "baseline_amount": a.baseline_amount, "known_devices": a.known_devices, "alerts": alerts,
            "total_sent": sent, "total_received": recv,
            "sim_swaps": db.query(TelecomEvent).filter(TelecomEvent.account_id == account_id).count(),
            "new_devices": db.query(DeviceEvent).filter(DeviceEvent.account_id == account_id).count(),
            "pin_resets": db.query(CredentialEvent).filter(CredentialEvent.account_id == account_id).count(),
            "transactions": [txn_dict(t) for t in txns]}
