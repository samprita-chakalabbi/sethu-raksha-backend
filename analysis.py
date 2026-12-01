"""NetworkX mule-network detection built from real transaction relationships in the database."""
import hashlib
from datetime import timedelta
import networkx as nx
from ..models import Transaction, Account, MuleConnection
from ..utils.common import utcnow

MIN_PASS_AMT = 20000
MIN_SINK_AMT = 50000
PASS_RATIO = 0.7
PASS_WINDOW = timedelta(hours=12)


def build_graph(db):
    G = nx.DiGraph()
    for t in db.query(Transaction).all():
        u, v = t.sender_id, t.receiver_id
        if G.has_edge(u, v):
            e = G[u][v]
            e["amount"] += t.amount
            e["count"] += 1
            e["txn_ids"].append(t.txn_id)
            e["first_ts"] = min(e["first_ts"], t.timestamp)
            e["last_ts"] = max(e["last_ts"], t.timestamp)
        else:
            G.add_edge(u, v, amount=t.amount, count=1, txn_ids=[t.txn_id], first_ts=t.timestamp, last_ts=t.timestamp)
    return G


def _node_stats(G, n):
    ins = [d for _, _, d in G.in_edges(n, data=True)]
    outs = [d for _, _, d in G.out_edges(n, data=True)]
    return {
        "in_amt": sum(d["amount"] for d in ins), "out_amt": sum(d["amount"] for d in outs),
        "first_in": min((d["first_ts"] for d in ins), default=None),
        "first_out": min((d["first_ts"] for d in outs), default=None),
    }


def _is_pass_through(s):
    if s["in_amt"] < MIN_PASS_AMT or s["first_in"] is None or s["first_out"] is None:
        return False
    gap = s["first_out"] - s["first_in"]
    return s["out_amt"] / s["in_amt"] >= PASS_RATIO and timedelta(0) <= gap <= PASS_WINDOW


def analyze(db):
    """Returns {'roles': {account: role}, 'networks': [...], 'graph': G, 'centrality': {...}}."""
    G = build_graph(db)
    stats = {n: _node_stats(G, n) for n in G.nodes}
    pass_through = {n for n, s in stats.items() if _is_pass_through(s)}
    sinks = [n for n in G.nodes if G.out_degree(n) == 0 and stats[n]["in_amt"] >= MIN_SINK_AMT]
    roles, networks = {}, []
    for sink in sinks:
        mules, frontier, depth_seen = set(), [(sink, 0)], {sink: 0}
        while frontier:
            node, d = frontier.pop(0)
            if d >= 4:
                continue
            for pred in G.predecessors(node):
                if pred in pass_through and pred not in mules:
                    mules.add(pred)
                    depth_seen[pred] = d + 1
                    frontier.append((pred, d + 1))
        if len(mules) < 2:
            continue
        victims = {p for m in mules for p in G.predecessors(m) if p not in mules and p != sink}
        nodes = mules | victims | {sink}
        sub = G.subgraph(nodes)
        total = sum(d["amount"] for u, v, d in sub.edges(data=True) if v in mules or v == sink)
        depth = max(depth_seen.values())
        nid = "NET-" + hashlib.sha1(sink.encode()).hexdigest()[:6].upper()
        risk = min(100, round(40 + 6 * len(mules) + 8 * depth + total / 40000))
        for m in mules:
            roles[m] = "mule"
        roles[sink] = "cashout"
        for v in victims:
            roles.setdefault(v, "victim")
        networks.append({"network_id": nid, "cashout": sink, "mules": sorted(mules), "victims": sorted(victims),
                         "depth": depth, "total_amount": round(total, 2), "risk": risk,
                         "edges": [(u, v) for u, v in sub.edges]})
    # Account-takeover victims and suspicious receivers come from scored transactions
    for t in db.query(Transaction).filter(Transaction.risk_score >= 60).all():
        feats = (t.explanation or {}).get("features", {})
        if feats.get("sim_swap_recent") or feats.get("new_device"):
            roles.setdefault(t.sender_id, "victim")
        if t.receiver_id not in roles:
            roles[t.receiver_id] = "suspicious"
    cent = nx.betweenness_centrality(G) if len(G) else {}
    return {"roles": roles, "networks": networks, "graph": G, "centrality": cent, "stats": stats}


def refresh_network(db):
    """Persist detected roles + mule connections so the scorer can use them as a feature."""
    res = analyze(db)
    roles = res["roles"]
    for acc in db.query(Account).all():
        acc.detected_role = roles.get(acc.account_id, "genuine")
    db.query(MuleConnection).delete()
    G = res["graph"]
    for net in res["networks"]:
        for u, v in net["edges"]:
            d = G[u][v]
            db.add(MuleConnection(network_id=net["network_id"], from_account=u, to_account=v,
                                  from_role=roles.get(u), to_role=roles.get(v), amount=d["amount"],
                                  txn_count=d["count"], created_at=utcnow()))
    db.commit()
    return res
