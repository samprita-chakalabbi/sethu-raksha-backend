from typing import Optional, Literal
from pydantic import BaseModel, Field, field_validator, model_validator

ACC = r"^[A-Za-z0-9\-_]{3,40}$"


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=120)
    password: str = Field(min_length=1, max_length=128)


class AnalyzeRequest(BaseModel):
    sender_id: str = Field(pattern=ACC)
    receiver_id: str = Field(pattern=ACC)
    amount: float = Field(gt=0, le=10_000_000)
    location: Optional[str] = Field(default=None, max_length=40)
    device_id: Optional[str] = Field(default=None, max_length=40)
    sim_status: Literal["NORMAL", "RECENT_SWAP"] = "NORMAL"
    pin_reset_recent: bool = False
    new_payee: Optional[bool] = None
    persist: bool = True

    @model_validator(mode="after")
    def _differ(self):
        if self.sender_id == self.receiver_id:
            raise ValueError("Sender and receiver must be different accounts")
        return self

    @field_validator("location", "device_id")
    @classmethod
    def _strip(cls, v):
        v = (v or "").strip()
        return v or None


class CaseCreate(BaseModel):
    transaction_id: str = Field(min_length=3, max_length=20)


class CaseUpdate(BaseModel):
    status: Optional[Literal["New", "Under Review", "Escalated", "Closed"]] = None
    decision: Optional[Literal["Confirmed fraud", "False positive", "Needs more information", "Escalate to law enforcement"]] = None
    assigned_to: Optional[str] = Field(default=None, max_length=120)


class NoteCreate(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
