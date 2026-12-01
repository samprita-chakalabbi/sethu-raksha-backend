"""End-to-end demo scenarios. Every step writes real rows and the result lists the steps for the UI feed."""
import random
from datetime import timedelta
from sqlalchemy import func
from ..models import (Account, Transaction, TelecomEvent, DeviceEvent, CredentialEvent, FraudAlert,
                      InvestigationCase, InvestigationNote, MuleConnection)
from ..utils.common import utcnow, iso
from ..graph.analysis import refresh_network
from .engine import analyze_and_store, score_transaction, apply_result, raise_alert_and_case
from .seed import make_account, _txn
from .audit import audit


def _n(db, scenario):
    return db.query(func.count(Account.id)).filter(Account.scenario == scenario).scalar()


def run_sim_swap(db, user_email):
    now = utcnow()
    k = _n(db, "sim_swap") + 1
    rng = random.Random(1000 + k)
    steps = []
    def step(title, detail, severity="info", ts=None, data=None):
        steps.append({"step": len(steps) + 1, "title": title, "detail": detail, "severity": severity,
                      "timestamp": iso(ts or utcnow()), "data": data or {}})

    victim = make_account(db, f"SimSwap-Victim-{k}", "victim", rng, "sim_swap", baseline=8000)
    payee = make_account(db, f"SimSwap-NewPayee-{k}", "suspicious", rng, "sim_swap")
    friends = [make_account(db, f"SimSwap-Friend-{k}-{i}", "genuine", rng, "sim_swap") for i in range(3)]
    db.flush()
    for i in range(10):
        ts = now - timedelta(days=rng.uniform(1, 20))
        _txn(db, victim, friends[i % 3], 8000 * rng.uniform(0.7, 1.3), ts, rng, label=False, scenario="sim_swap")
    db.flush()
    hist = db.query(Transaction).filter(Transaction.scenario == "sim_swap", Transaction.sender_id == victim.account_id).all()
    for t in sorted(hist, key=lambda x: x.timestamp):
        apply_result(t, score_transaction(db, {"sender_id": t.sender_id, "receiver_id": t.receiver_id, "amount": t.amount,
                                               "location": t.location, "device_id": t.device_id}, t.timestamp))
        t.txn_id = f"TXN-{100000 + t.id}"
    db.commit()
    step("Normal transaction history", f"{len(hist)} routine transfers over 20 days, average about Rs 8,000. All scored LOW.",
         "safe", data={"account": victim.account_id, "max_score": max(t.risk_score for t in hist)})

    t_sim, t_dev, t_pin = now - timedelta(minutes=48), now - timedelta(minutes=33), now - timedelta(minutes=19)
    db.add(TelecomEvent(account_id=victim.account_id, detail="SIM swapped to a new IMSI", timestamp=t_sim, scenario="sim_swap"))
    step("SIM swap detected", "Telecom feed reports the victim's number moved to a new SIM.", "warn", t_sim, {"account": victim.account_id})
    dev = f"DEV-ATK{k:03d}"
    db.add(DeviceEvent(account_id=victim.account_id, device_id=dev, is_new=True, timestamp=t_dev, scenario="sim_swap"))
    step("New device login", f"Banking app login from unrecognised device {dev}.", "warn", t_dev)
    db.add(CredentialEvent(account_id=victim.account_id, timestamp=t_pin, scenario="sim_swap"))
    step("PIN reset", "Transaction PIN reset via OTP sent to the swapped SIM.", "warn", t_pin)
    db.commit()

    amount = 95000
    step("Large transfer to a new payee", f"Rs {amount:,} requested to {payee.account_id}, a first-time payee.", "warn", now)
    payload = {"sender_id": victim.account_id, "receiver_id": payee.account_id, "amount": amount, "location": "Delhi",
               "device_id": dev}
    res, txn, alert, case = analyze_and_store(db, payload, at=now, scenario="sim_swap", label=True, user_email=user_email)
    step("Risk engine analyses the combined signals",
         f"Rule score {res['rule_score']:.0f}, ML probability {res['ml_score']:.0f}%, final score {res['risk_score']}.",
         "info", data={"factors": res["factors"]})
    step("Critical alert generated", f"{alert.alert_id if alert else 'No alert'}: category {res['category']}, recommended action {res['action']}.",
         "critical", data={"alert_id": alert.alert_id if alert else None})
    step("Transaction held for review", f"{txn.txn_id} status: {txn.status}. Needs authorised human approval; no real funds moved.", "critical")
    step("Fraud case created", f"{case.case_id if case else 'No case'} opened with status New.", "critical",
         data={"case_id": case.case_id if case else None})
    refresh_network(db)
    audit(db, user_email, "SIMULATION_SIM_SWAP", txn.txn_id, {"score": res["risk_score"]})
    return {"scenario": "sim_swap", "steps": steps, "transaction_id": txn.txn_id, "risk_score": res["risk_score"],
            "category": res["category"], "action": res["action"], "alert_id": alert.alert_id if alert else None,
            "case_id": case.case_id if case else None}


def run_mule_network(db, user_email):
    now = utcnow()
    k = _n(db, "mule_network") + 1
    rng = random.Random(2000 + k)
    steps = []
    def step(title, detail, severity="info", ts=None, data=None):
        steps.append({"step": len(steps) + 1, "title": title, "detail": detail, "severity": severity,
                      "timestamp": iso(ts or utcnow()), "data": data or {}})
    mk = lambda tag, role: make_account(db, f"Mule{k}-{tag}", role, rng, "mule_network")
    victims = [mk(f"V{i}", "victim") for i in range(3)]
    l1 = [mk(f"M{i}", "mule") for i in range(2)]
    l2, cash = mk("M2", "mule"), mk("CASH", "cashout")
    db.flush()
    base = now - timedelta(hours=3)
    plan = [(victims[0], l1[0], 112000, 0), (victims[1], l1[1], 74000, 14), (victims[2], l1[0], 58000, 27)]
    first = None
    for s, r, amt, mins in plan:
        t = _txn(db, s, r, amt, base + timedelta(minutes=mins), rng, label=True, scenario="mule_network")
        first = first or t
    db.flush()
    step("Victim accounts send money", "Three victims transfer Rs 58,000 to Rs 112,000 each to first-time payees.", "warn",
         base, {"victims": [v.account_id for v in victims]})
    got = {l1[0].account_id: 112000 + 58000, l1[1].account_id: 74000}
    layer = []
    for m in l1:
        layer.append(_txn(db, m, l2, got[m.account_id] * 0.94, base + timedelta(minutes=70 + len(layer) * 6), rng, label=True, scenario="mule_network"))
    step("Money moves through mule accounts", f"{l1[0].account_id} and {l1[1].account_id} forward about 94% of what they receive to {l2.account_id} within 90 minutes.", "warn", base + timedelta(minutes=70))
    total_in = sum(got.values()) * 0.94
    last = _txn(db, l2, cash, total_in * 0.92, base + timedelta(minutes=140), rng, label=True, scenario="mule_network")
    db.flush()
    step("Funds move towards a cash-out account", f"{l2.account_id} sends Rs {last.amount:,.0f} to {cash.account_id}, which never sends money onward.", "warn", base + timedelta(minutes=140))
    for t in db.query(Transaction).filter(Transaction.txn_id.like("TMP-%")).all():
        t.txn_id = f"TXN-{100000 + t.id}"
    db.commit()
    res = refresh_network(db)
    mine = next((n for n in res["networks"] if cash.account_id == n["cashout"]), None)
    G = res["graph"]
    step("Multiple suspicious connections identified",
         f"Graph now has {G.number_of_edges()} edges. Pass-through ratio and timing flag {len(mine['mules']) if mine else 0} mule accounts.", "warn")
    if not mine:
        step("Network not detected", "NetworkX did not find a mule chain.", "info")
        return {"scenario": "mule_network", "steps": steps}
    step("NetworkX analyses the transaction graph",
         f"Backward walk from cash-out account found network {mine['network_id']}: depth {mine['depth']}, Rs {mine['total_amount']:,.0f} routed.",
         "info", data={"network_id": mine["network_id"], "mules": mine["mules"], "cashout": mine["cashout"]})
    # Rescore the chain with the new network knowledge, then raise a network-level alert + case
    chain_txns = db.query(Transaction).filter(Transaction.scenario == "mule_network").order_by(Transaction.timestamp).all()
    for t in chain_txns:
        r = score_transaction(db, {"sender_id": t.sender_id, "receiver_id": t.receiver_id, "amount": t.amount,
                                   "location": t.location, "device_id": t.device_id}, t.timestamp)
        apply_result(t, r)
    final_txn = chain_txns[-1]
    summary = [f"Mule network {mine['network_id']}: {len(mine['victims'])} victims, {len(mine['mules'])} mules, 1 cash-out",
               f"Rs {mine['total_amount']:,.0f} routed with depth {mine['depth']}",
               "Pass-through ratio above 70% within 12 hours at each mule"]
    net_res = {"risk_score": mine["risk"], "category": "CRITICAL" if mine["risk"] >= 80 else "HIGH", "summary": summary}
    alert, case = raise_alert_and_case(db, final_txn, net_res, created=utcnow(), alert_type="MULE_NETWORK")
    if case:
        case.connected_accounts = mine["victims"] + mine["mules"] + [mine["cashout"]]
    db.commit()
    step("Network identified", f"Network {mine['network_id']} risk {mine['risk']}/100. Mule accounts: {len(mine['mules'])}.", "critical")
    step("Fraud alert and investigation case generated", f"{alert.alert_id} and {case.case_id} created for analyst review (simulation only).", "critical",
         data={"alert_id": alert.alert_id, "case_id": case.case_id})
    audit(db, user_email, "SIMULATION_MULE_NETWORK", mine["network_id"], {"risk": mine["risk"]})
    return {"scenario": "mule_network", "steps": steps, "network_id": mine["network_id"], "risk_score": mine["risk"],
            "alert_id": alert.alert_id, "case_id": case.case_id}


def reset_simulation(db, user_email):
    accs = [a.account_id for a in db.query(Account).filter(Account.scenario.isnot(None)).all()]
    case_ids = [c.case_id for c in db.query(InvestigationCase).filter(InvestigationCase.scenario.isnot(None)).all()]
    n = {"accounts": len(accs), "cases": len(case_ids)}
    if case_ids:
        db.query(InvestigationNote).filter(InvestigationNote.case_id.in_(case_ids)).delete(synchronize_session=False)
    for M in (InvestigationCase, FraudAlert, Transaction):
        n[M.__tablename__] = db.query(M).filter(M.scenario.isnot(None)).delete(synchronize_session=False)
    for M in (TelecomEvent, DeviceEvent, CredentialEvent):
        db.query(M).filter(M.scenario.isnot(None)).delete(synchronize_session=False)
    db.query(Account).filter(Account.scenario.isnot(None)).delete(synchronize_session=False)
    db.commit()
    refresh_network(db)
    audit(db, user_email, "SIMULATION_RESET", "simulation", n)
    return {"reset": True, "removed": n}
