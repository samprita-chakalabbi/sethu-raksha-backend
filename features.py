"""Feature extraction: turns a transaction + stored events + user baseline into model inputs."""
from datetime import timedelta
import math
import numpy as np
from sqlalchemy import func
from ..models import Transaction, TelecomEvent, CredentialEvent, Account

FEATURES = [
    "sim_swap_recent", "new_device", "pin_reset_recent", "amount_ratio", "amount_zscore",
    "new_payee", "unusual_location", "velocity_24h", "mule_connection", "night_hour",
]
LABELS = {
    "sim_swap_recent": "Recent SIM swap", "new_device": "New / unrecognised device",
    "pin_reset_recent": "Recent PIN reset", "amount_ratio": "Amount vs. user baseline",
    "amount_zscore": "Amount deviation (z-score)", "new_payee": "New payee",
    "unusual_location": "Unusual location", "velocity_24h": "Transaction velocity (24h)",
    "mule_connection": "Link to mule network", "night_hour": "Night-time transfer",
}
WINDOW = timedelta(hours=72)


def _nan(x):
    return x is None or (isinstance(x, float) and math.isnan(x))


def extract(db, sender: Account, receiver: Account, p: dict, at):
    """Returns (features, signals). Missing inputs become NaN; the model and rules both handle NaN."""
    signals = {}
    # Telecom signal
    sim_ev = (db.query(TelecomEvent)
              .filter(TelecomEvent.account_id == sender.account_id, TelecomEvent.event_type == "SIM_SWAP",
                      TelecomEvent.timestamp <= at, TelecomEvent.timestamp >= at - WINDOW)
              .order_by(TelecomEvent.timestamp.desc()).first())
    sim_flag = 1.0 if (p.get("sim_status") == "RECENT_SWAP" or sim_ev) else 0.0
    signals["sim_minutes_ago"] = int((at - sim_ev.timestamp).total_seconds() // 60) if sim_ev else None

    # Credential signal
    pin_ev = (db.query(CredentialEvent)
              .filter(CredentialEvent.account_id == sender.account_id, CredentialEvent.event_type == "PIN_RESET",
                      CredentialEvent.timestamp <= at, CredentialEvent.timestamp >= at - WINDOW)
              .order_by(CredentialEvent.timestamp.desc()).first())
    pin_flag = 1.0 if (p.get("pin_reset_recent") or pin_ev) else 0.0
    signals["pin_minutes_ago"] = int((at - pin_ev.timestamp).total_seconds() // 60) if pin_ev else None

    # Device signal (missing device id -> NaN, treated as no evidence)
    dev = p.get("device_id")
    known = sender.known_devices or []
    new_dev = float("nan") if not dev else (0.0 if dev in known else 1.0)

    # Behavioural baseline for amount
    base, std = sender.baseline_amount, sender.baseline_std
    if _nan(base):
        hist = (db.query(func.avg(Transaction.amount)).filter(Transaction.sender_id == sender.account_id,
                                                              Transaction.timestamp < at).scalar())
        base = float(hist) if hist else float("nan")
    if _nan(std) or not std:
        std = base * 0.4 if not _nan(base) else float("nan")
    amt = float(p["amount"])
    ratio = amt / base if (not _nan(base) and base > 0) else float("nan")
    z = (amt - base) / std if (not _nan(std) and std > 0) else float("nan")
    signals["baseline"] = None if _nan(base) else round(base, 2)

    # Payee history
    if p.get("new_payee") is None:
        prior = (db.query(func.count(Transaction.id))
                 .filter(Transaction.sender_id == sender.account_id, Transaction.receiver_id == receiver.account_id,
                         Transaction.timestamp < at).scalar())
        new_payee = 1.0 if prior == 0 else 0.0
    else:
        new_payee = 1.0 if p["new_payee"] else 0.0

    loc, home = p.get("location"), sender.home_city
    unusual_loc = float("nan") if (not loc or not home) else (0.0 if loc == home else 1.0)

    vel = (db.query(func.count(Transaction.id))
           .filter(Transaction.sender_id == sender.account_id, Transaction.timestamp < at,
                   Transaction.timestamp >= at - timedelta(hours=24)).scalar())
    mule = 1.0 if receiver.detected_role in ("mule", "cashout") else 0.0
    ist_hour = (at + timedelta(hours=5, minutes=30)).hour
    night = 1.0 if ist_hour < 5 else 0.0

    feats = {"sim_swap_recent": sim_flag, "new_device": new_dev, "pin_reset_recent": pin_flag,
             "amount_ratio": ratio, "amount_zscore": z, "new_payee": new_payee,
             "unusual_location": unusual_loc, "velocity_24h": float(vel), "mule_connection": mule,
             "night_hour": night}
    return feats, signals


def to_array(feats: dict) -> np.ndarray:
    return np.array([[feats.get(f, np.nan) for f in FEATURES]], dtype=float)
