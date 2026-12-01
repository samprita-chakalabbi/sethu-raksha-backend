from ..models import AuditLog


def audit(db, user_email, action, entity, detail=None):
    db.add(AuditLog(user_email=user_email or "system", action=action, entity=entity, detail=detail or {}))
    db.commit()
