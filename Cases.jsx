import { useEffect, useState } from "react";
import { FolderPlus, Loader2, MessageSquarePlus, Save } from "lucide-react";
import { api, errMsg } from "../services/api";
import { useFetch } from "../hooks/useFetch";
import { PageHeader, Loading, ErrorBox, Empty, RiskBadge, when } from "../components/ui";
import { category } from "../components/util";

const STATUSES = ["New", "Under Review", "Escalated", "Closed"];
const DECISIONS = ["Confirmed fraud", "False positive", "Needs more information", "Escalate to law enforcement"];
const ST_CLS = { New: "bg-cyan-100 text-cyan-900", "Under Review": "bg-yellow-100 text-yellow-900", Escalated: "bg-red-100 text-red-800", Closed: "bg-emerald-100 text-emerald-800" };

export default function Cases() {
  const [status, setStatus] = useState("");
  const [sel, setSel] = useState(null);
  const [txn, setTxn] = useState("");
  const [msg, setMsg] = useState(null);
  const { data, error, loading, reload } = useFetch(() => api.cases({ status: status || undefined }), [status]);
  const current = data?.items.find((c) => c.case_id === sel) || null;
  useEffect(() => { if (data && !current && data.items.length) setSel(data.items[0].case_id); }, [data]); // eslint-disable-line

  const open = async (e) => {
    e.preventDefault();
    try { const c = await api.openCase(txn.trim()); setMsg({ ok: true, t: `Opened ${c.case_id}` }); setTxn(""); setSel(c.case_id); reload(true); }
    catch (err) { setMsg({ ok: false, t: errMsg(err) }); }
  };

  return (
    <>
      <PageHeader title="Case management" subtitle="Investigate alerts, record notes and decisions. Closing a case needs a decision. Actions are simulated and need human approval.">
        <form onSubmit={open} className="flex gap-2">
          <input className="input !w-44" placeholder="Transaction ID" value={txn} onChange={(e) => setTxn(e.target.value)} aria-label="Transaction ID" required />
          <button className="btn-primary"><FolderPlus className="h-4 w-4" /> Open case</button>
        </form>
      </PageHeader>
      {msg && <p className={`mb-4 rounded-lg p-3 text-sm ${msg.ok ? "bg-emerald-50 text-emerald-800" : "bg-red-50 text-red-800"}`} role="status">{msg.t}</p>}

      <div className="mb-4 flex flex-wrap gap-2">
        {["", ...STATUSES].map((s) => (
          <button key={s || "all"} onClick={() => setStatus(s)} className={`rounded-full px-3.5 py-1.5 text-sm font-medium ${status === s ? "bg-brand-orange text-white" : "bg-navy-800 text-mist-200 hover:bg-navy-700"}`}>
            {s || "All"} {s ? `(${data?.counts?.[s] || 0})` : data ? `(${Object.values(data.counts).reduce((a, b) => a + b, 0)})` : ""}
          </button>))}
      </div>

      {loading && !data ? <Loading /> : error ? <ErrorBox message={error} onRetry={reload} /> : (
        <div className="grid gap-4 lg:grid-cols-[380px_1fr]">
          <div className="card max-h-[680px] overflow-y-auto p-2">
            {!data.items.length ? <Empty title="No cases in this status" hint="Run a simulation or open a case from a transaction." /> : data.items.map((c) => (
              <button key={c.case_id} onClick={() => setSel(c.case_id)} className={`mb-1 w-full rounded-xl p-3 text-left transition-colors ${sel === c.case_id ? "bg-navy-800 text-white" : "hover:bg-mist-100"}`}>
                <div className="flex items-center justify-between"><b>{c.case_id}</b><span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${ST_CLS[c.status]}`}>{c.status}</span></div>
                <div className={`mt-1 text-xs ${sel === c.case_id ? "text-mist-300" : "text-ink-500"}`}>{c.transaction_id} | score {c.risk_score} | {when(c.created_at)}</div>
              </button>))}
          </div>
          {current ? <CaseDetail key={current.case_id} c={current} onChange={() => reload(true)} /> : <div className="card p-6"><Empty title="Select a case" /></div>}
        </div>
      )}
    </>
  );
}

function CaseDetail({ c, onChange }) {
  const [status, setStatus] = useState(c.status);
  const [decision, setDecision] = useState(c.decision || "");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState(null);
  const run = async (fn, ok) => {
    setBusy(true); setMsg(null);
    try { await fn(); setMsg({ ok: true, t: ok }); onChange(); } catch (e) { setMsg({ ok: false, t: errMsg(e) }); } finally { setBusy(false); }
  };
  return (
    <section className="card space-y-5 p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div><h2 className="text-xl font-bold">{c.case_id}</h2><p className="text-sm text-ink-500">Transaction {c.transaction_id} | Alert {c.alert_id || "none"} | Detected {when(c.created_at)}</p></div>
        <div className="flex items-center gap-2"><RiskBadge category={category(c.risk_score)} /><span className="text-2xl font-extrabold">{c.risk_score}</span></div>
      </div>
      <div><h3 className="mb-2 text-sm font-bold">Detection reasons</h3><ul className="list-disc space-y-1 pl-5 text-sm text-ink-700">{c.reasons?.map((r, i) => <li key={i}>{r}</li>)}</ul></div>
      <div><h3 className="mb-2 text-sm font-bold">Connected accounts</h3><div className="flex flex-wrap gap-2">{c.connected_accounts?.map((a) => <span key={a} className="rounded-md bg-mist-100 px-2 py-1 text-xs font-medium">{a}</span>)}</div></div>

      <div className="grid gap-3 rounded-xl bg-mist-50 p-4 sm:grid-cols-[1fr_1.3fr_auto]">
        <div><label className="label" htmlFor="st">Case status</label><select id="st" className="input" value={status} onChange={(e) => setStatus(e.target.value)}>{STATUSES.map((s) => <option key={s}>{s}</option>)}</select></div>
        <div><label className="label" htmlFor="dc">Decision</label><select id="dc" className="input" value={decision} onChange={(e) => setDecision(e.target.value)}><option value="">No decision yet</option>{DECISIONS.map((d) => <option key={d}>{d}</option>)}</select></div>
        <div className="flex items-end"><button className="btn-primary w-full" disabled={busy} onClick={() => run(() => api.updateCase(c.case_id, { status, ...(decision ? { decision } : {}) }), "Case saved")}>
          {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />} Save</button></div>
        {c.decision && <p className="text-xs text-ink-500 sm:col-span-3">Decision recorded: <b>{c.decision}</b> by {c.decision_by}</p>}
      </div>
      {msg && <p className={`rounded-lg p-3 text-sm ${msg.ok ? "bg-emerald-50 text-emerald-800" : "bg-red-50 text-red-800"}`} role="status">{msg.t}</p>}

      <div>
        <h3 className="mb-2 text-sm font-bold">Investigation notes</h3>
        {c.notes?.length ? <ul className="mb-3 space-y-2">{c.notes.map((n, i) => <li key={i} className="card-soft p-3 text-sm"><p>{n.text}</p><p className="mt-1 text-xs text-ink-500">{n.author} | {when(n.created_at)}</p></li>)}</ul> : <p className="mb-3 text-sm text-ink-500">No notes yet. Record what you checked and why.</p>}
        <div className="flex gap-2"><input className="input" value={note} onChange={(e) => setNote(e.target.value)} placeholder="Add an investigation note" aria-label="Note" />
          <button className="btn-dark" disabled={!note.trim() || busy} onClick={() => run(async () => { await api.addNote(c.case_id, note); setNote(""); }, "Note added")}><MessageSquarePlus className="h-4 w-4" /> Add</button></div>
      </div>
    </section>
  );
}
