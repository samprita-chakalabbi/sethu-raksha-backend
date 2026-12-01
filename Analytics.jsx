import { Bar, BarChart, CartesianGrid, Cell, ComposedChart, Legend, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../services/api";
import { useFetch } from "../hooks/useFetch";
import { PageHeader, Loading, ErrorBox, CAT, compact } from "../components/ui";

const Panel = ({ title, note, children, cls = "" }) => (
  <section className={`card p-5 ${cls}`}><h2 className="font-bold">{title}</h2>{note && <p className="text-xs text-ink-500">{note}</p>}<div className="mt-3 h-64">{children}</div></section>
);

export default function Analytics() {
  const a = useFetch(api.analytics, []);
  const r = useFetch(api.riskDistribution, []);
  if ((a.loading && !a.data) || (r.loading && !r.data)) return <Loading label="Loading analytics" />;
  if (a.error || r.error) return <ErrorBox message={a.error || r.error} onRetry={() => { a.reload(); r.reload(); }} />;
  const d = a.data, f = d.false_alerts, m = d.model_metrics, ms = d.mule_stats;
  const cm = m.confusion_matrix;
  const imp = Object.entries(m.feature_importance).map(([k, v]) => ({ name: k.replaceAll("_", " "), v })).sort((x, y) => y.v - x.v);

  return (
    <>
      <PageHeader title="Analytics" subtitle={d.disclaimer} />
      <div className="grid gap-5 lg:grid-cols-2">
        <Panel title="Fraud trends" note="High and critical alerts per week, with the amount involved.">
          <ResponsiveContainer><ComposedChart data={d.fraud_trends}><CartesianGrid stroke="#E7EBF3" vertical={false} /><XAxis dataKey="week" /><YAxis yAxisId="l" width={30} /><YAxis yAxisId="r" orientation="right" tickFormatter={compact} width={50} /><Tooltip formatter={(v, n) => (n === "Amount" ? compact(v) : v)} /><Legend />
            <Bar yAxisId="r" dataKey="amount" name="Amount" fill="#22D3EE" radius={[6, 6, 0, 0]} /><Line yAxisId="l" dataKey="alerts" name="Alerts" stroke="#FF7A1A" strokeWidth={3} dot /></ComposedChart></ResponsiveContainer>
        </Panel>
        <Panel title="Risk distribution" note="Transactions by risk category.">
          <ResponsiveContainer><BarChart data={r.data.categories.map((c) => ({ ...c, name: CAT[c.category].label }))}><CartesianGrid stroke="#E7EBF3" vertical={false} /><XAxis dataKey="name" /><YAxis width={34} /><Tooltip /><Bar dataKey="count" name="Transactions" radius={[6, 6, 0, 0]}>{r.data.categories.map((c) => <Cell key={c.category} fill={CAT[c.category].hex} />)}</Bar></BarChart></ResponsiveContainer>
        </Panel>
        <Panel title="Fraudulent transaction amounts" note="High and critical transactions grouped by amount band.">
          <ResponsiveContainer><BarChart data={d.amount_bands}><CartesianGrid stroke="#E7EBF3" vertical={false} /><XAxis dataKey="band" /><YAxis width={34} /><Tooltip formatter={(v, n, p) => [v, `${n} (${compact(p.payload.amount)} total)`]} /><Bar dataKey="count" name="Transactions" fill="#FF7A1A" radius={[6, 6, 0, 0]} /></BarChart></ResponsiveContainer>
        </Panel>
        <Panel title="Most common detection reasons" note="Signals that fired on transactions scored 30 or higher.">
          <ResponsiveContainer><BarChart data={d.top_reasons} layout="vertical" margin={{ left: 40 }}><CartesianGrid stroke="#E7EBF3" horizontal={false} /><XAxis type="number" /><YAxis type="category" dataKey="reason" width={150} tick={{ fontSize: 11 }} /><Tooltip /><Bar dataKey="count" name="Transactions" fill="#0891B2" radius={[0, 6, 6, 0]} /></BarChart></ResponsiveContainer>
        </Panel>
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-2">
        <section className="card p-5"><h2 className="font-bold">Mule network statistics</h2>
          <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-3">{[["Networks", ms.networks], ["Mule accounts", ms.mule_accounts], ["Cash-out accounts", ms.cashout_accounts], ["Victim accounts", ms.victim_accounts], ["Suspicious accounts", ms.suspicious_accounts], ["Amount routed", compact(ms.amount_routed)]].map(([k, v]) => (
            <div key={k} className="card-soft p-3"><div className="text-xs text-ink-500">{k}</div><div className="text-2xl font-bold">{v}</div></div>))}</div></section>
        <section className="card p-5"><h2 className="font-bold">Genuine-user false alerts</h2><p className="text-xs text-ink-500">Genuine customers (synthetic ground truth) who were stopped or asked for extra checks.</p>
          <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4">{[["Genuine transactions", f.genuine_total], ["Held or blocked", f.genuine_hold_block], ["Step-up checks", f.genuine_step_up], ["False alert rate", `${f.false_alert_rate}%`]].map(([k, v]) => (
            <div key={k} className="card-soft p-3"><div className="text-xs text-ink-500">{k}</div><div className="text-2xl font-bold">{v}</div></div>))}</div>
          <p className="mt-3 text-sm text-ink-700">Detection rate on synthetic fraud: <b>{f.detection_rate}%</b> ({f.fraud_caught} of {f.fraud_total}). Friction on genuine users: <b>{f.friction_rate}%</b>.</p></section>
      </div>

      <section className="card mt-5 p-5">
        <h2 className="font-bold">Model evaluation ({m.model_type})</h2><p className="text-xs text-ink-500">{m.data}. Held-out test set of {m.test_rows} rows.</p>
        <div className="mt-3 grid gap-5 lg:grid-cols-[1fr_1fr]">
          <div>
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">{[["Accuracy", m.accuracy], ["Precision", m.precision], ["Recall", m.recall], ["F1", m.f1], ["ROC-AUC", m.roc_auc], ["Fraud rate", m.fraud_rate]].map(([k, v]) => <div key={k} className="card-soft p-3"><div className="text-xs text-ink-500">{k}</div><div className="text-xl font-bold">{v}</div></div>)}</div>
            <div className="mt-3 grid max-w-xs grid-cols-2 gap-2 text-center text-sm">{[["True negative", cm.tn, "bg-emerald-50"], ["False positive", cm.fp, "bg-yellow-50"], ["False negative", cm.fn, "bg-red-50"], ["True positive", cm.tp, "bg-cyan-50"]].map(([k, v, c]) => <div key={k} className={`rounded-lg p-2 ${c}`}><div className="text-lg font-bold">{v}</div><div className="text-xs text-ink-500">{k}</div></div>)}</div>
          </div>
          <div className="h-64"><ResponsiveContainer><BarChart data={imp} layout="vertical" margin={{ left: 40 }}><XAxis type="number" hide /><YAxis type="category" dataKey="name" width={130} tick={{ fontSize: 11 }} /><Tooltip /><Bar dataKey="v" name="Importance" fill="#FF7A1A" radius={[0, 6, 6, 0]} /></BarChart></ResponsiveContainer></div>
        </div>
      </section>
    </>
  );
}
