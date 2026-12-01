from datetime import datetime, timezone

ACTION_FOR = {"LOW": "ALLOW", "MEDIUM": "STEP-UP", "HIGH": "HOLD", "CRITICAL": "BLOCK"}
ACTION_TEXT = {
    "ALLOW": "No additional friction. Transaction proceeds (simulated).",
    "STEP-UP": "Request additional verification (OTP / biometric) in the simulation.",
    "HOLD": "Send to a fraud analyst for review before release.",
    "BLOCK": "Recommend blocking the simulated transaction and raise a critical alert. Needs authorised human approval.",
}
STATUS_FOR_ACTION = {
    "ALLOW": "COMPLETED",
    "STEP-UP": "PENDING_VERIFICATION",
    "HOLD": "HELD_FOR_REVIEW",
    "BLOCK": "HELD_PENDING_APPROVAL",
}
LOCATIONS = ["Mumbai", "Delhi", "Bengaluru", "Chennai", "Hyderabad", "Pune", "Kolkata",
             "Mysuru", "Jaipur", "Ahmedabad", "Lucknow", "Kochi"]


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)


def category_for(score: float) -> str:
    if score >= 80:
        return "CRITICAL"
    if score >= 60:
        return "HIGH"
    if score >= 30:
        return "MEDIUM"
    return "LOW"


def iso(dt):
    return dt.isoformat() + "Z" if dt else None
