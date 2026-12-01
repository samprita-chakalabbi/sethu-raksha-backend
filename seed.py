"""Reproducible synthetic demo data (fixed seed). No real people, banks or credentials."""
import random
from datetime import timedelta
from ..models import (User, Account, Transaction, TelecomEvent, DeviceEvent, CredentialEvent, InvestigationCase)
from ..utils.common import utcnow, LOCATIONS
from ..utils.security import hash_account, hash_password
from ..graph.analysis import refresh_network
from .engine import score_transaction, apply_result, raise_alert_and_case

DEMO_USERS = [
    ("admin@setu-raksha.demo", "Admin@123", "Priya Menon (Admin)", "admin"),
    ("analyst@setu-raksha.demo", "Analyst@123", "Arjun Rao (Analyst)", "analyst"),
]


def make_account(db, alias, role="genuine", rng=None, scenario=None, baseline=None):
    rng = rng or random.Random(alias)
    base = baseline or rng.choice([2500, 5000, 8000, 12000, 20000]) * rng.uniform(0.8, 1.2)
    acc = Account(account_id=hash_account(alias), alias=alias, synthetic_role=role, home_city=rng.choice(LOCATIONS),
                  baseline_amount=round(base, 2), baseline_std=round(base * 0.35, 2),
                  known_devices=[f"DEV-{rng.randrange(16**6):06X}" for _ in range(rng.choice([1, 1, 2]))],
                  scenario=scenario)
    db.add(acc)
    return acc


def _txn(db, s, r, amount, ts, rng, label=False, loc=None, dev=None, scenario=None):
    t = Transaction(txn_id=f"TMP-{db.query(Transaction).count() + 1}-{rng.randrange(10**6)}", sender_id=s.account_id,
                    receiver_id=r.account_id, amount=round(amount, 0), timestamp=ts, is_fraud_label=label, scenario=scenario,
                    location=loc or (s.home_city if rng.random() < 0.9 else rng.choice(LOCATIONS)),
                    device_id=dev or s.known_devices[0])
    db.add(t)
    return t


def seed_database(db):
    if db.query(Account).count() > 0:
        return False
    rng = random.Random(42)
    now = utcnow()
    for email, pw, name, role in DEMO_USERS:
        db.add(User(email=email, password_hash=hash_password(pw), full_name=name, role=role))

    genuine = [make_account(db, f"Customer-{i:03d}", "genuine", random.Random(i)) for i in range(1, 91)]
    chains = []
    for c in range(3):
        mk = lambda tag, role: make_account(db, f"Chain{c}-{tag}", role, random.Random(f"{c}{tag}"))
        chains.append({"victims": [mk(f"V{i}", "victim") for i in range(3)], "l1": [mk(f"M{i}", "mule") for i in range(2)],
                       "l2": mk("M2", "mule"), "cash": mk("CASH", "cashout")})
    suspicious = [make_account(db, f"Susp-{i}", "suspicious", random.Random(900 + i)) for i in range(6)]
    db.flush()
    pool = genuine + [v for ch in chains for v in ch["victims"]]

    # Normal history: each account has a small set of regular payees
    for acc in pool:
        payees = rng.sample([g for g in genuine if g is not acc], 5)
        for _ in range(rng.randint(4, 7)):
            ts = now - timedelta(days=rng.uniform(0.2, 28), hours=0)
            ts = ts.replace(hour=rng.choice([8, 9, 10, 11, 12, 14, 15, 17, 18, 19, 20, 21]), minute=rng.randrange(60))
            amt = min(acc.baseline_amount * rng.lognormvariate(0, 0.3), 40000)
            _txn(db, acc, rng.choice(payees), amt, ts, rng)

    # Account-takeover cases (label=fraud) with telecom / device / credential signals
    victims = rng.sample(genuine, 24)
    for i, v in enumerate(victims):
        ts = now - timedelta(days=rng.uniform(0.3, 26))
        dev = f"DEV-ATK{rng.randrange(16**5):05X}"
        full = rng.random() < 0.7
        db.add(TelecomEvent(account_id=v.account_id, detail="SIM swapped to new IMSI", timestamp=ts - timedelta(minutes=rng.randint(120, 300))))
        db.add(DeviceEvent(account_id=v.account_id, device_id=dev, is_new=True, timestamp=ts - timedelta(minutes=rng.randint(40, 100))))
        if full:
            db.add(CredentialEvent(account_id=v.account_id, timestamp=ts - timedelta(minutes=rng.randint(10, 35))))
        _txn(db, v, suspicious[i % 6], v.baseline_amount * rng.uniform(4, 11), ts, rng, label=True, loc=rng.choice(LOCATIONS), dev=dev)

    # Genuine users who look odd (used to measure false alerts)
    for i, g in enumerate(rng.sample([x for x in genuine if x not in victims], 12)):
        ts = now - timedelta(days=rng.uniform(0.3, 26))
        kind = i % 4
        dev = g.known_devices[0]
        if kind in (0, 3):  # upgraded phone
            dev = f"DEV-NEW{rng.randrange(16**5):05X}"
            db.add(DeviceEvent(account_id=g.account_id, device_id=dev, is_new=True, timestamp=ts - timedelta(hours=3)))
        if kind == 1:  # replaced SIM legitimately
            db.add(TelecomEvent(account_id=g.account_id, detail="SIM replaced at retail store", timestamp=ts - timedelta(hours=20)))
        if kind == 3:  # lost phone: new device + PIN reset
            db.add(CredentialEvent(account_id=g.account_id, timestamp=ts - timedelta(hours=2)))
        amt = g.baseline_amount * (3.2 if kind == 2 else rng.uniform(0.8, 1.4))
        _txn(db, g, rng.choice(genuine), amt, ts, rng, label=False, dev=dev)

    # Mule chains: victims -> L1 -> L2 -> cash-out within a few hours
    for c, ch in enumerate(chains):
        t0 = now - timedelta(days=3 + 4.5 * c, hours=rng.randint(0, 5))
        amounts = [rng.randint(60, 150) * 1000 for _ in ch["victims"]]
        routes = [ch["l1"][0], ch["l1"][1], ch["l1"][0]]
        got = {id(m): 0 for m in ch["l1"]}
        for i, v in enumerate(ch["victims"]):
            _txn(db, v, routes[i], amounts[i], t0 + timedelta(minutes=12 * i), rng, label=True, dev=v.known_devices[0])
            got[id(routes[i])] += amounts[i]
        for m in ch["l1"]:
            _txn(db, m, ch["l2"], got[id(m)] * 0.93, t0 + timedelta(minutes=75), rng, label=True)
        _txn(db, ch["l2"], ch["cash"], sum(got.values()) * 0.93 * 0.92, t0 + timedelta(minutes=150), rng, label=True)
    db.commit()

    refresh_network(db)  # structural roles first (mule / cash-out)
    rows = db.query(Transaction).order_by(Transaction.timestamp).all()
    for t in rows:
        p = {"sender_id": t.sender_id, "receiver_id": t.receiver_id, "amount": t.amount, "location": t.location,
             "device_id": t.device_id}
        res = score_transaction(db, p, at=t.timestamp)
        apply_result(t, res)
        t.txn_id = f"TXN-{100000 + t.id}"
        db.flush()
    db.commit()
    for t in rows:
        raise_alert_and_case(db, t, {"risk_score": t.risk_score, "category": t.category, "summary": t.explanation["summary"]})
    db.commit()
    refresh_network(db)  # add ATO victims / suspicious receivers

    # Give seeded cases a realistic mix of statuses
    statuses = ["New", "Under Review", "Escalated", "Closed", "New", "Under Review"]
    for i, case in enumerate(db.query(InvestigationCase).order_by(InvestigationCase.id)):
        case.status = statuses[i % len(statuses)]
        if case.status == "Closed":
            case.decision = "Confirmed fraud" if i % 2 else "False positive"
            case.decision_by = "analyst@setu-raksha.demo"
    db.commit()
    return True
