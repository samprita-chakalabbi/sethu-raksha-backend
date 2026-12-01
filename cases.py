from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import InvestigationCase, InvestigationNote, Transaction, FraudAlert
from ..schemas import CaseCreate, CaseUpdate, NoteCreate
from ..services.audit import audit
from ..services.engine import connected_accounts
from ..utils.common import utcnow
from ..utils.serialize import case_dict
from .deps import current_user

router = APIRouter(prefix="/api/cases", tags=["cases"])


def _get(db, case_id):
    c = db.query(InvestigationCase).filter(InvestigationCase.case_id == case_id).first()
    if not c:
        raise HTTPException(404, f"Case {case_id} not found.")
    return c


def _full(db, c):
    notes = db.query(InvestigationNote).filter(InvestigationNote.case_id == c.case_id).order_by(InvestigationNote.id).all()
    return case_dict(c, notes)


@router.get("")
def list_cases(status: str = "", db: Session = Depends(get_db), _=Depends(current_user)):
    q = db.query(InvestigationCase)
    if status:
        q = q.filter(InvestigationCase.status == status)
    rows = q.order_by(InvestigationCase.created_at.desc()).all()
    counts = {}
    for c in db.query(InvestigationCase.status).all():
        counts[c[0]] = counts.get(c[0], 0) + 1
    return {"items": [_full(db, c) for c in rows], "counts": counts, "total": len(rows)}


@router.get("/{case_id}")
def get_case(case_id: str, db: Session = Depends(get_db), _=Depends(current_user)):
    return _full(db, _get(db, case_id))


@router.post("", status_code=201)
def open_case(body: CaseCreate, db: Session = Depends(get_db), user=Depends(current_user)):
    t = db.query(Transaction).filter(Transaction.txn_id == body.transaction_id).first()
    if not t:
        raise HTTPException(404, f"Transaction {body.transaction_id} not found.")
    existing = db.query(InvestigationCase).filter(InvestigationCase.transaction_id == t.txn_id).first()
    if existing:
        raise HTTPException(409, f"Case {existing.case_id} already exists for this transaction.")
    alert = db.query(FraudAlert).filter(FraudAlert.transaction_id == t.txn_id).first()
    c = InvestigationCase(transaction_id=t.txn_id, alert_id=alert.alert_id if alert else None, risk_score=t.risk_score,
                          reasons=(t.explanation or {}).get("summary", ["Opened manually by analyst"]),
                          connected_accounts=connected_accounts(db, [t.sender_id, t.receiver_id]), status="New",
                          assigned_to=user.email, scenario=t.scenario, created_at=utcnow(), updated_at=utcnow())
    db.add(c)
    db.flush()
    c.case_id = f"CASE-{c.id:04d}"
    db.commit()
    audit(db, user.email, "CASE_OPENED", c.case_id, {"transaction": t.txn_id})
    return _full(db, c)


@router.put("/{case_id}")
def update_case(case_id: str, body: CaseUpdate, db: Session = Depends(get_db), user=Depends(current_user)):
    c = _get(db, case_id)
    changes = body.model_dump(exclude_none=True)
    if not changes:
        raise HTTPException(422, "Nothing to update. Send a status, decision or assignee.")
    if "decision" in changes:
        c.decision, c.decision_by = changes["decision"], user.email
    if "status" in changes:
        if changes["status"] == "Closed" and not (c.decision or changes.get("decision")):
            raise HTTPException(422, "Record a decision before closing the case.")
        c.status = changes["status"]
    if "assigned_to" in changes:
        c.assigned_to = changes["assigned_to"]
    c.updated_at = utcnow()
    db.commit()
    audit(db, user.email, "CASE_UPDATED", c.case_id, changes)
    return _full(db, c)


@router.post("/{case_id}/notes", status_code=201)
def add_note(case_id: str, body: NoteCreate, db: Session = Depends(get_db), user=Depends(current_user)):
    c = _get(db, case_id)
    db.add(InvestigationNote(case_id=c.case_id, author=user.email, text=body.text.strip()))
    c.updated_at = utcnow()
    db.commit()
    audit(db, user.email, "CASE_NOTE_ADDED", c.case_id)
    return _full(db, c)
