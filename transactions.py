from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Transaction, Account, TelecomEvent, DeviceEvent, CredentialEvent
from ..schemas import AnalyzeRequest
from ..services.engine import analyze_and_store, EngineError
from ..services.audit import audit
from ..utils.serialize import txn_dict, result_dict, iso
from .deps import current_user

router = APIRouter(prefix="/api", tags=["transactions"])
SORTS = {"timestamp": Transaction.timestamp, "amount": Transaction.amount, "risk_score": Transaction.risk_score,
         "txn_id": Transaction.txn_id}


@router.get("/transactions")
def list_transactions(search: str = "", category: str = "", action: str = "", status: str = "",
                      min_amount: float = 0, sort_by: str = "timestamp", order: str = "desc",
                      page: int = Query(1, ge=1), page_size: int = Query(25, ge=1, le=100),
                      db: Session = Depends(get_db), _=Depends(current_user)):
    q = db.query(Transaction)
    if search:
        s = f"%{search.strip()}%"
        q = q.filter(or_(Transaction.txn_id.ilike(s), Transaction.sender_id.ilike(s), Transaction.receiver_id.ilike(s),
                         Transaction.location.ilike(s)))
    if category:
        q = q.filter(Transaction.category == category.upper())
    if action:
        q = q.filter(Transaction.action == action.upper())
    if status:
        q = q.filter(Transaction.status == status)
    if min_amount:
        q = q.filter(Transaction.amount >= min_amount)
    col = SORTS.get(sort_by, Transaction.timestamp)
    q = q.order_by(col.asc() if order == "asc" else col.desc(), Transaction.id.desc())
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()
    return {"items": [txn_dict(t) for t in items], "total": total, "page": page, "page_size": page_size}


@router.get("/transactions/{transaction_id}")
def get_transaction(transaction_id: str, db: Session = Depends(get_db), _=Depends(current_user)):
    t = db.query(Transaction).filter(Transaction.txn_id == transaction_id).first()
    if not t:
        raise HTTPException(404, f"Transaction {transaction_id} not found.")
    d = txn_dict(t, detail=True)
    ids = t.sender_id
    d["events"] = (
        [{"type": "SIM_SWAP", "detail": e.detail, "timestamp": iso(e.timestamp)} for e in
         db.query(TelecomEvent).filter(TelecomEvent.account_id == ids, TelecomEvent.timestamp <= t.timestamp).order_by(TelecomEvent.timestamp.desc()).limit(3)]
        + [{"type": "NEW_DEVICE", "detail": e.device_id, "timestamp": iso(e.timestamp)} for e in
           db.query(DeviceEvent).filter(DeviceEvent.account_id == ids, DeviceEvent.timestamp <= t.timestamp).order_by(DeviceEvent.timestamp.desc()).limit(3)]
        + [{"type": "PIN_RESET", "detail": "Credential reset", "timestamp": iso(e.timestamp)} for e in
           db.query(CredentialEvent).filter(CredentialEvent.account_id == ids, CredentialEvent.timestamp <= t.timestamp).order_by(CredentialEvent.timestamp.desc()).limit(3)])
    return d


def _analyze(body: AnalyzeRequest, db: Session, user):
    try:
        res, txn, alert, case = analyze_and_store(db, body.model_dump(), persist=body.persist, user_email=user.email)
    except EngineError as e:
        raise HTTPException(e.status, str(e))
    audit(db, user.email, "ANALYZE_TRANSACTION", txn.txn_id if txn else "dry-run",
          {"score": res["risk_score"], "category": res["category"], "action": res["action"]})
    return result_dict(res, txn, alert, case)


@router.post("/transactions/analyze")
def analyze_txn(body: AnalyzeRequest, db: Session = Depends(get_db), user=Depends(current_user)):
    return _analyze(body, db, user)
