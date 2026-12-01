from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import FraudAlert, Account, Transaction
from ..schemas import AnalyzeRequest
from ..utils.serialize import alert_dict
from .deps import current_user
from .transactions import _analyze

router = APIRouter(prefix="/api/fraud", tags=["fraud"])


@router.post("/analyze")
def analyze(body: AnalyzeRequest, db: Session = Depends(get_db), user=Depends(current_user)):
    return _analyze(body, db, user)


@router.get("/alerts")
def alerts(severity: str = "", limit: int = 100, db: Session = Depends(get_db), _=Depends(current_user)):
    q = db.query(FraudAlert)
    if severity:
        q = q.filter(FraudAlert.severity == severity.upper())
    rows = q.order_by(FraudAlert.created_at.desc()).limit(min(limit, 500)).all()
    return {"items": [alert_dict(a) for a in rows], "total": q.count()}


@router.get("/alerts/{alert_id}")
def alert(alert_id: str, db: Session = Depends(get_db), _=Depends(current_user)):
    a = db.query(FraudAlert).filter(FraudAlert.alert_id == alert_id).first()
    if not a:
        raise HTTPException(404, f"Alert {alert_id} not found.")
    t = db.query(Transaction).filter(Transaction.txn_id == a.transaction_id).first()
    d = alert_dict(a)
    d["transaction"] = {"amount": t.amount, "sender_id": t.sender_id, "receiver_id": t.receiver_id, "status": t.status} if t else None
    return d


@router.get("/accounts")
def accounts(search: str = "", limit: int = 40, db: Session = Depends(get_db), _=Depends(current_user)):
    """Synthetic account IDs (hashed) so the Detection Engine form can offer real choices."""
    q = db.query(Account)
    if search:
        q = q.filter(Account.account_id.ilike(f"%{search}%") | Account.alias.ilike(f"%{search}%"))
    rows = q.order_by(Account.id).limit(min(limit, 200)).all()
    return {"items": [{"account_id": a.account_id, "alias": a.alias, "home_city": a.home_city,
                       "known_devices": a.known_devices, "detected_role": a.detected_role,
                       "baseline_amount": a.baseline_amount} for a in rows]}
