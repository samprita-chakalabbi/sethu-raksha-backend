from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, JSON, Text
from ..database import Base
from ..utils.common import utcnow


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String(120), unique=True, index=True, nullable=False)
    full_name = Column(String(120))
    role = Column(String(20), default="analyst")  # admin | analyst
    password_hash = Column(String(200), nullable=False)
    created_at = Column(DateTime, default=utcnow)


class Account(Base):
    __tablename__ = "accounts"
    id = Column(Integer, primary_key=True)
    account_id = Column(String(20), unique=True, index=True, nullable=False)  # hashed public id
    alias = Column(String(60))
    synthetic_role = Column(String(20), default="genuine")  # ground truth, evaluation only
    detected_role = Column(String(20), default="genuine")   # output of graph analysis
    home_city = Column(String(40))
    baseline_amount = Column(Float)
    baseline_std = Column(Float)
    known_devices = Column(JSON, default=list)
    scenario = Column(String(30), index=True)
    created_at = Column(DateTime, default=utcnow)


class Transaction(Base):
    __tablename__ = "transactions"
    id = Column(Integer, primary_key=True)
    txn_id = Column(String(20), unique=True, index=True)
    sender_id = Column(String(20), index=True)
    receiver_id = Column(String(20), index=True)
    amount = Column(Float)
    location = Column(String(40))
    device_id = Column(String(40))
    device_status = Column(String(12), default="TRUSTED")  # TRUSTED | NEW
    timestamp = Column(DateTime, index=True)
    risk_score = Column(Float, default=0)
    rule_score = Column(Float, default=0)
    ml_score = Column(Float, default=0)
    category = Column(String(10), default="LOW", index=True)
    action = Column(String(10), default="ALLOW")
    status = Column(String(30), default="COMPLETED")
    explanation = Column(JSON)
    is_fraud_label = Column(Boolean)  # synthetic ground truth; null for analyst-entered
    scenario = Column(String(30), index=True)


class TelecomEvent(Base):
    __tablename__ = "telecom_events"
    id = Column(Integer, primary_key=True)
    account_id = Column(String(20), index=True)
    event_type = Column(String(20), default="SIM_SWAP")
    detail = Column(String(200))
    timestamp = Column(DateTime, index=True)
    scenario = Column(String(30), index=True)


class DeviceEvent(Base):
    __tablename__ = "device_events"
    id = Column(Integer, primary_key=True)
    account_id = Column(String(20), index=True)
    device_id = Column(String(40))
    is_new = Column(Boolean, default=True)
    timestamp = Column(DateTime, index=True)
    scenario = Column(String(30), index=True)


class CredentialEvent(Base):
    __tablename__ = "credential_events"
    id = Column(Integer, primary_key=True)
    account_id = Column(String(20), index=True)
    event_type = Column(String(20), default="PIN_RESET")
    timestamp = Column(DateTime, index=True)
    scenario = Column(String(30), index=True)


class FraudAlert(Base):
    __tablename__ = "fraud_alerts"
    id = Column(Integer, primary_key=True)
    alert_id = Column(String(20), unique=True, index=True)
    alert_type = Column(String(20), default="TRANSACTION")  # TRANSACTION | MULE_NETWORK
    transaction_id = Column(String(20), index=True)
    account_id = Column(String(20))
    severity = Column(String(10))
    risk_score = Column(Float)
    reasons = Column(JSON)
    status = Column(String(20), default="OPEN")
    created_at = Column(DateTime, default=utcnow, index=True)
    scenario = Column(String(30), index=True)


class MuleConnection(Base):
    __tablename__ = "mule_connections"
    id = Column(Integer, primary_key=True)
    network_id = Column(String(20), index=True)
    from_account = Column(String(20), index=True)
    to_account = Column(String(20), index=True)
    from_role = Column(String(20))
    to_role = Column(String(20))
    amount = Column(Float)
    txn_count = Column(Integer, default=1)
    created_at = Column(DateTime, default=utcnow)


class InvestigationCase(Base):
    __tablename__ = "investigation_cases"
    id = Column(Integer, primary_key=True)
    case_id = Column(String(20), unique=True, index=True)
    transaction_id = Column(String(20), index=True)
    alert_id = Column(String(20))
    risk_score = Column(Float)
    reasons = Column(JSON)
    connected_accounts = Column(JSON)
    status = Column(String(20), default="New")  # New | Under Review | Escalated | Closed
    decision = Column(String(40))
    decision_by = Column(String(120))
    assigned_to = Column(String(120))
    created_at = Column(DateTime, default=utcnow, index=True)
    updated_at = Column(DateTime, default=utcnow)
    scenario = Column(String(30), index=True)


class InvestigationNote(Base):
    __tablename__ = "investigation_notes"
    id = Column(Integer, primary_key=True)
    case_id = Column(String(20), index=True)
    author = Column(String(120))
    text = Column(Text)
    created_at = Column(DateTime, default=utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True)
    user_email = Column(String(120))
    action = Column(String(60))
    entity = Column(String(60))
    detail = Column(JSON)
    created_at = Column(DateTime, default=utcnow, index=True)
