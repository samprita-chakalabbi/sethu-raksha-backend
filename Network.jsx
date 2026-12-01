import { useEffect, useRef, useState } from "react";
import cytoscape from "cytoscape";
import { Eraser, RefreshCw } from "lucide-react";
import { api, errMsg } from "../services/api";
import { useFetch } from "../hooks/useFetch";
import { PageHeader, Loading, ErrorBox, Empty, RiskBadge, money, compact, when } from "../components/ui";

export const ROLE = {
  genuine: { label: "Genuine", color: "#94A3B8" }, victim: { label: "Victim", color: "#22D3EE" },
  suspicious: { label: "Suspicious", color: "#EAB308" }, mule: { label: "Mule", color: "#FF7A1A" },
  cashout: { label: "Cash-out", color: "#DC2626" },
};

export default function Network() {
  const [roles, setRoles] = useState([]);
  const [net, setNet] = useState("");
  const [genuine, setGenuine] = useState(false);
  const [layout, setLayout] = useState("cose");
  const [cleared, setCleared] = useState(false);
  const [sel, setSel] = useState(null);
  const box = useRef(null);
  const cy = useRef(null);
  const { data, error, loading, reload } = useFetch(() => api.graph({ role: roles.join(","), network_id: net, include_genuine: genuine }), [roles.join(","), net, genuine]);

  useEffect(() => {
    if (!box.current) return undefined;
    cy.current = cytoscape({
      container: box.current, minZoom: 0.2, maxZoom: 3,
      style: [
        { selector: "node", style: { "background-color": "data(color)", label: "data(short)", color: "#DDE3EF", "font-size": 9, "text-valign": "bottom", "text-margin-y": 4, width: "data(size)", height: "data(size)", "border-width": 2, "border-color": "#0C1630" } },
        { selector: "node:selected", style: { "border-color": "#fff", "border-width": 3 } },
        { selector: "edge", style: { width: "data(w)", "line-color": "#4A5C8F", "target-arrow-color": "#4A5C8F", "target-arrow-shape": "triangle", "curve-style": "bezier", opacity: 0.85, label: "data(label)", "font-size": 8, color: "#9FB0D6", "text-background-color": "#0C1630", "text-background-opacity": 0.8, "text-background-padding": 2 } },
        { selector: "edge.hot", style: { "line-color": "#FF7A1A", "target-arrow-color": "#FF7A1A" } },
      ],
    });
    cy.current.on("tap", "node", (e) => setSel(e.target.id()));
    cy.current.on("tap", (e) => { if (e.target === cy.current) setSel(null); });
    return () => cy.current?.destroy();
  }, []);

  useEffect(() => {
    const c = cy.current;
    if (!c || !data) return;
    c.elements().remove();
    if (cleared) return;
    const roleOf = Object.fromEntries(data.nodes.map((n) => [n.id, n.role]));
    c.add([
      ...data.nodes.map((n) => ({ data: { id: n.id, short: n.id.slice(3, 9), color: ROLE[n.role]?.color, size: 16 + Math.min(22, Math.log10(n.in_amount + n.out_amount + 10) * 3) } })),
      ...data.edges.map((e) => ({ data: { id: e.id, source: e.source, target: e.target, w: 1 + Math.min(4, Math.log10(e.amount + 10) - 2), label: compact(e.amount) }, classes: ["mule", "cashout"].includes(roleOf[e.target]) ? "hot" : "" })),
    ]);
    c.layout(layout === "cose" ? { name: "cose", animate: false, nodeRepulsion: 9000, idealEdgeLength: 70, padding: 20 } : { name: "breadthfirst", directed: true, spacingFactor: 1.1, padding: 20 }).run();
  }, [data, cleared, layout]);

  const toggle = (r) => setRoles((p) => (p.includes(r) ? p.filter((x) => x !== r) : [...p, r]));
  const s = data?.stats;

  return (
    <>
      <PageHeader title="Mule network visualisation" subtitle="Built from real synthetic transaction relationships. NetworkX flags pass-through mules, cash-out sinks and the victims feeding them.">
        <button className="btn-dark" onClick={() => { setCleared(true); setSel(null); }}><Eraser className="h-4 w-4" /> Clear network</button>
        <button className="btn-primary" onClick={() => { setCleared(false); reload(); }}><RefreshCw className="h-4 w-4" /> Reload network</button>
      </PageHeader>

      {s && (
        <div className="mb-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
          {[["Networks found", s.networks], ["Mule accounts", s.mule_accounts], ["Cash-out accounts", s.cashout_accounts], ["Amount routed", compact(s.amount_routed)]].map(([k, v]) => (
            <div key={k} className="card p-3"><div className="text-xs text-ink-500">{k}</div><div className="text-2xl font-bold">{v}</div></div>))}
        </div>
      )}

      <div className="card mb-4 flex flex-wrap items-center gap-x-5 gap-y-3 p-4">
        <div className="flex flex-wrap gap-2" role="group" aria-label="Filter by account type">
          {Object.entries(ROLE).map(([k, v]) => (
            <button key={k} onClick={() => toggle(k)} aria-pressed={roles.includes(k)}
              className={`flex items-center gap-2 rounded-full px-3 py-1.5 text-sm font-medium ring-1 transition ${roles.includes(k) ? "bg-navy-800 text-white ring-navy-800" : "bg-white text-ink-700 ring-mist-300 hover:bg-mist-100"}`}>
              <span className="h-3 w-3 rounded-full" style={{ background: v.color }} /> {v.label}
            </button>))}
        </div>
        <select className="input !w-auto" value={net} onChange={(e) => { setNet(e.target.value); setCleared(false); }} aria-label="Network">
          <option value="">All networks</option>{data?.networks.map((n) => <option key={n.network_id} value={n.network_id}>{n.network_id} (risk {n.risk})</option>)}
        </select>
        <select className="input !w-auto" value={layout} onChange={(e) => setLayout(e.target.value)} aria-label="Layout"><option value="cose">Force layout</option><option value="breadthfirst">Flow layout</option></select>
        <label className="flex items-center gap-2 text-sm text-ink-700"><input type="checkbox" checked={genuine} onChange={(e) => setGenuine(e.target.checked)} /> Include connected genuine accounts</label>
      </div>

      <div className="grid gap-4 lg:grid-cols-[1fr_340px]">
        <div className="relative overflow-hidden rounded-2xl bg-navy-900 ring-1 ring-navy-700">
          <div ref={box} className="h-[560px] w-full" aria-label="Account network graph" />
          {loading && <div className="absolute inset-0 grid place-items-center bg-navy-900/70"><Loading label="Building graph" /></div>}
          {error && <div className="absolute inset-x-4 top-4"><ErrorBox message={error} onRetry={reload} /></div>}
          {!loading && !error && (cleared || data?.nodes.length === 0) && (
            <div className="absolute inset-0 grid place-items-center text-center text-mist-300"><div><p className="font-semibold text-white">{cleared ? "Network cleared" : "No accounts match these filters"}</p><p className="mt-1 text-sm">{cleared ? "Choose Reload network to draw it again." : "Remove a filter to see more accounts."}</p></div></div>
          )}
          <div className="absolute bottom-3 left-3 flex flex-wrap gap-3 rounded-lg bg-navy-950/80 px-3 py-2 text-xs text-mist-200">
            {Object.values(ROLE).map((v) => <span key={v.label} className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full" style={{ background: v.color }} />{v.label}</span>)}
          </div>
        </div>
        <AccountPanel id={sel} />
      </div>

      {data?.networks.length > 0 && (
        <div className="card mt-4 overflow-x-auto">
          <table className="w-full"><thead className="bg-mist-50"><tr>{["Network", "Victims", "Mules", "Cash-out", "Depth", "Amount routed", "Risk"].map((h) => <th key={h} className="th">{h}</th>)}</tr></thead>
            <tbody className="divide-y divide-mist-100">{data.networks.map((n) => (
              <tr key={n.network_id} className="hover:bg-mist-50"><td className="td font-semibold">{n.network_id}</td><td className="td">{n.victims.length}</td><td className="td">{n.mules.length}</td><td className="td">{n.cashout}</td><td className="td">{n.depth}</td><td className="td">{money(n.total_amount)}</td><td className="td font-bold">{n.risk}</td></tr>))}</tbody></table>
        </div>
      )}
    </>
  );
}

function AccountPanel({ id }) {
  const { data, error, loading } = useFetch(() => (id ? api.account(id) : Promise.resolve(null)), [id]);
  return (
    <aside className="card max-h-[560px] overflow-y-auto p-4">
      {!id ? <Empty title="Select an account" hint="Click a node in the graph to see its details and connected transactions." />
        : loading ? <Loading /> : error ? <p className="text-sm text-red-700">{error}</p> : data && (
          <div className="space-y-3">
            <div><div className="text-xs text-ink-500">Account (hashed)</div><div className="font-bold">{data.account_id}</div>
              <span className="mt-1 inline-flex items-center gap-2 text-sm"><span className="h-3 w-3 rounded-full" style={{ background: ROLE[data.role]?.color }} />{ROLE[data.role]?.label}</span></div>
            <div className="grid grid-cols-2 gap-2 text-sm">
              {[["Sent", money(data.total_sent)], ["Received", money(data.total_received)], ["Alerts", data.alerts], ["Home city", data.home_city], ["SIM swaps", data.sim_swaps], ["New devices", data.new_devices], ["PIN resets", data.pin_resets], ["Usual amount", money(data.baseline_amount)]].map(([k, v]) => (
                <div key={k} className="card-soft p-2"><div className="text-xs text-ink-500">{k}</div><div className="font-semibold">{v}</div></div>))}
            </div>
            <h3 className="text-sm font-bold">Connected transactions</h3>
            <ul className="space-y-2">{data.transactions.map((t) => (
              <li key={t.txn_id} className="card-soft p-2.5 text-xs">
                <div className="flex items-center justify-between"><b>{t.txn_id}</b><RiskBadge category={t.category} /></div>
                <div className="mt-1 text-ink-700">{t.sender_id === data.account_id ? "Sent to" : "Received from"} {t.sender_id === data.account_id ? t.receiver_id : t.sender_id}</div>
                <div className="text-ink-500">{money(t.amount)} | {when(t.timestamp)}</div></li>))}</ul>
          </div>)}
    </aside>
  );
}
