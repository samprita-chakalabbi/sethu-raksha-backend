import { useEffect, useState } from "react";
import { ArrowDown, ArrowUp, ChevronLeft, ChevronRight, FolderPlus, Search } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { api, errMsg } from "../services/api";
import { useFetch } from "../hooks/useFetch";
import { PageHeader, Loading, ErrorBox, Empty, RiskBadge, ActionBadge, Drawer, money, when } from "../components/ui";
import RiskExplanation from "../components/RiskExplanation";

const COLS = [
  ["txn_id", "Transaction"], ["sender_id", "Sender"], ["receiver_id", "Receiver"], ["amount", "Amount"], ["location", "Location"],
  ["device_status", "Device"], ["timestamp", "Time"], ["risk_score", "Score"], ["category", "Risk"], ["action", "Action"],
];
const SORTABLE = new Set(["txn_id", "amount", "timestamp", "risk_score"]);

export default function Transactions() {
  const [f, setF] = useState({ search: "", category: "", action: "", min_amount: "", sort_by: "timestamp", order: "desc", page: 1 });
  const [q, setQ] = useState("");
  const [sel, setSel] = useState(null);
  const nav = useNavigate();
  useEffect(() => { const id = setTimeout(() => setF((p) => ({ ...p, search: q, page: 1 })), 300); return () => clearTimeout(id); }, [q]);
  const { data, error, loading, reload } = useFetch(() => api.transactions({ ...f, min_amount: f.min_amount || undefined, page_size: 20 }), [JSON.stringify(f)]);
  const set = (k, v) => setF((p) => ({ ...p, [k]: v, page: 1 }));
  const sort = (k) => SORTABLE.has(k) && setF((p) => ({ ...p, sort_by: k, order: p.sort_by === k && p.order === "desc" ? "asc" : "desc", page: 1 }));
  const pages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1;

  return (
    <>
      <PageHeader title="Transaction monitoring" subtitle="Every transaction with its risk score, category and recommended action. Select a row to see why it was scored that way." />
      <div className="card mb-4 grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-5">
        <div className="relative lg:col-span-2">
          <Search className="absolute left-3 top-3 h-4 w-4 text-ink-500" />
          <input className="input pl-9" placeholder="Search ID, account or location" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search" />
        </div>
        <select className="input" value={f.category} onChange={(e) => set("category", e.target.value)} aria-label="Risk category">
          <option value="">All risk levels</option><option value="LOW">Low</option><option value="MEDIUM">Medium</option><option value="HIGH">High</option><option value="CRITICAL">Critical</option>
        </select>
        <select className="input" value={f.action} onChange={(e) => set("action", e.target.value)} aria-label="Action">
          <option value="">All actions</option><option value="ALLOW">Allow</option><option value="STEP-UP">Step-up</option><option value="HOLD">Hold</option><option value="BLOCK">Block</option>
        </select>
        <input className="input" type="number" min="0" placeholder="Minimum amount (₹)" value={f.min_amount} onChange={(e) => set("min_amount", e.target.value)} aria-label="Minimum amount" />
      </div>

      <div className="card overflow-hidden">
        {loading && !data ? <Loading /> : error ? <div className="p-4"><ErrorBox message={error} onRetry={reload} /></div> : !data.items.length ? (
          <Empty title="No transactions match these filters" hint="Clear a filter or search term to see more." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-mist-50">
                <tr>{COLS.map(([k, l]) => (
                  <th key={k} className={`th ${SORTABLE.has(k) ? "cursor-pointer select-none hover:text-ink-900" : ""}`} onClick={() => sort(k)}>
                    <span className="inline-flex items-center gap-1">{l}{f.sort_by === k && (f.order === "desc" ? <ArrowDown className="h-3 w-3" /> : <ArrowUp className="h-3 w-3" />)}</span>
                  </th>))}</tr>
              </thead>
              <tbody className="divide-y divide-mist-100">
                {data.items.map((t) => (
                  <tr key={t.txn_id} className="cursor-pointer hover:bg-mist-50" onClick={() => setSel(t.txn_id)}>
                    <td className="td font-semibold">{t.txn_id}</td><td className="td">{t.sender_id}</td><td className="td">{t.receiver_id}</td>
                    <td className="td font-medium">{money(t.amount)}</td><td className="td">{t.location}</td>
                    <td className="td"><span className={t.device_status === "NEW" ? "font-semibold text-brand-orange" : "text-ink-500"}>{t.device_status === "NEW" ? "New device" : "Trusted"}</span></td>
                    <td className="td text-ink-500">{when(t.timestamp)}</td><td className="td font-bold">{t.risk_score}</td>
                    <td className="td"><RiskBadge category={t.category} /></td><td className="td"><ActionBadge action={t.action} /></td>
                  </tr>))}
              </tbody>
            </table>
          </div>
        )}
        {data && (
          <div className="flex items-center justify-between border-t border-mist-100 px-4 py-3 text-sm text-ink-700">
            <span>{data.total} transactions, page {data.page} of {pages}</span>
            <div className="flex gap-2">
              <button className="btn-ghost px-3 py-1.5" disabled={f.page <= 1} onClick={() => setF((p) => ({ ...p, page: p.page - 1 }))}><ChevronLeft className="h-4 w-4" /> Previous</button>
              <button className="btn-ghost px-3 py-1.5" disabled={f.page >= pages} onClick={() => setF((p) => ({ ...p, page: p.page + 1 }))}>Next <ChevronRight className="h-4 w-4" /></button>
            </div>
          </div>
        )}
      </div>
      <Detail id={sel} onClose={() => setSel(null)} onCase={() => nav("/cases")} />
    </>
  );
}

function Detail({ id, onClose, onCase }) {
  const { data, error, loading } = useFetch(() => (id ? api.transaction(id) : Promise.resolve(null)), [id]);
  const [msg, setMsg] = useState("");
  useEffect(() => setMsg(""), [id]);
  const open = async () => {
    try { const c = await api.openCase(id); setMsg(`Opened ${c.case_id}`); setTimeout(onCase, 700); }
    catch (e) { setMsg(errMsg(e)); }
  };
  return (
    <Drawer open={!!id} onClose={onClose} title={id || ""} wide>
      {loading && <div className="text-ink-700"><Loading /></div>}
      {error && <p className="text-red-700">{error}</p>}
      {data && (
        <div className="space-y-5">
          <dl className="grid grid-cols-2 gap-3 text-sm">
            {[["Sender", data.sender_id], ["Receiver", data.receiver_id], ["Amount", money(data.amount)], ["Location", data.location],
              ["Device", `${data.device_id || "unknown"} (${data.device_status})`], ["Time", when(data.timestamp)], ["Status", data.status.replaceAll("_", " ")]].map(([k, v]) => (
              <div key={k} className="card-soft p-3"><dt className="text-xs text-ink-500">{k}</dt><dd className="font-semibold break-all">{v}</dd></div>))}
          </dl>
          <RiskExplanation data={{ ...data.explanation, risk_score: data.risk_score, category: data.category, action: data.action, rule_score: data.rule_score, ml_score: data.ml_score }} />
          {data.events.length > 0 && (
            <div>
              <h3 className="mb-2 text-sm font-bold">Associated events</h3>
              <ul className="space-y-1.5 text-sm">{data.events.map((e, i) => <li key={i} className="card-soft flex justify-between p-2.5"><span className="font-semibold">{e.type.replace("_", " ")}</span><span className="text-ink-500">{e.detail} | {when(e.timestamp)}</span></li>)}</ul>
            </div>
          )}
          <div className="flex items-center gap-3">
            <button className="btn-primary" onClick={open}><FolderPlus className="h-4 w-4" /> Open investigation case</button>
            {msg && <span className="text-sm text-ink-700" role="status">{msg}</span>}
          </div>
        </div>
      )}
    </Drawer>
  );
}
