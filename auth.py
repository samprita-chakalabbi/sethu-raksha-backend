from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import User, AuditLog
from ..schemas import LoginRequest
from ..utils.security import verify_password, create_token
from ..utils.serialize import iso
from ..services.audit import audit
from .deps import current_user, require_admin

router = APIRouter(prefix="/api", tags=["auth"])


@router.post("/auth/login")
def login(body: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == body.email.strip().lower()).first()
    if not user or not verify_password(body.password, user.password_hash):
        audit(db, body.email[:120], "LOGIN_FAILED", "auth")
        raise HTTPException(401, "Incorrect email or password.")
    audit(db, user.email, "LOGIN", "auth")
    return {"access_token": create_token(user.email, user.role), "token_type": "bearer",
            "user": {"email": user.email, "full_name": user.full_name, "role": user.role}}


@router.get("/auth/me")
def me(user: User = Depends(current_user)):
    return {"email": user.email, "full_name": user.full_name, "role": user.role}


@router.get("/audit-logs")
def audit_logs(limit: int = 50, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    rows = db.query(AuditLog).order_by(AuditLog.id.desc()).limit(min(limit, 200)).all()
    return {"items": [{"user": r.user_email, "action": r.action, "entity": r.entity, "detail": r.detail,
                       "created_at": iso(r.created_at)} for r in rows]}
