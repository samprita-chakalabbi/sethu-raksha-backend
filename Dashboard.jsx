import { Link } from "react-router-dom";
import { Activity, ShieldCheck, AlertTriangle, Siren, IndianRupee, Target, Radio } from "lucide-react";
import { Area, AreaChart, CartesianGrid, Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../services/api";
import { useFetch } from "../hooks/useFetch";
import { PageHeader, StatCard, Loading, ErrorBox, Empty, RiskBadge, ActionBadge, CAT, money, compact, when } from "../components/ui";

const FEED_CLS = { critical: "bg-red-500", high: "bg-orange-500", warn: "bg-yellow-400", info: "bg-cyan-400" };

export default function Dashboard() {
  const stats = useFetch(api.stats, [], 8000);
  const act = useFetch(api.activity, [], 5000);
  if (stats.loading && !stats.data) return <Loading label="Loading control room" />;
  if (stats.error && !stats.data) return <ErrorBox message={stats.error} onRetry={stats.reload} />;
  const s = stats.data;
  const dist = s.risk_distribution.map((d) => ({ name: CAT[d.category].label, value: d.count, fill: CAT[d.category].hex }));

  return (
    <>
      <PageHeader title="Control room" subtitle={`Scored by rules plus a ${s.model.type} model (synthetic training data, ROC-AUC ${s.model.roc_auc}). Detection rate is measured on labelled synthetic scenarios only.`}>
        <span className="inline-flex items-center gap-2 rounded-full bg-navy-800 px-3 py-1.5 text-xs font-medium text-mist-200"><Radio className="live-dot h-3.5 w-3.5 text-brand-cyan" /> Live, refreshing every 5s</span>
      </PageHeader>

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-3 xl:grid-cols-6">
        <StatCard icon={Activity} label="Analysed" value={s.total_transactions.toLocaleString()} sub="transactions" accent="bg-cyan-100 text-cyan-800" />
        <StatCard icon={ShieldCheck} label="Safe" value={s.safe_transactions.toLocaleString()} tone="text-emerald-700" accent="bg-emerald-100 text-emerald-700" sub="low risk, allowed" />
        <StatCard icon={AlertTriangle} label="Suspicious" value={s.suspicious_transactions} tone="text-yellow-700" accent="bg-yellow-100 text-yellow-700" sub="medium and high risk" />
        <StatCard icon={Siren} label="Critical alerts" value={s.critical_alerts} tone="text-red-700" accent="bg-red-100 text-red-700" sub={`${s.open_cases} cases open`} />
        <StatCard icon={IndianRupee} label="Under review" value={compact(s.amount_under_review)} accent="bg-orange-100 text-orange-700" sub="held or awaiting step-up" />
        <StatCard icon={Target} label="Detection rate" value={`${s.detection_rate}%`} accent="bg-cyan-100 text-cyan-800" sub={`${s.detection.fraud_caught} of ${s.detection.fraud_total} synthetic frauds`} />
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-3">
        <section className="card p-5 lg:col-span-2">
          <h2 className="font-bold">Transaction activity, last 14 days</h2>
          <p className="mb-3 text-xs text-ink-500">Flagged means risk score 30 or higher.</p>
          <div className="h-64">
            {act.data ? (
              <ResponsiveContainer>
                <AreaChart data={act.data.timeline}>
                  <defs>
                    <linearGradient id="gt" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor="#22D3EE" stopOpacity=".5" /><stop offset="1" stopColor="#22D3EE" stopOpacity="0" /></linearGradient>
                    <linearGradient id="gf" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor="#FF7A1A" stopOpacity=".6" /><stop offset="1" stopColor="#FF7A1A" stopOpacity="0" /></linearGradient>
                  </defs>
                  <CartesianGrid stroke="#E7EBF3" vertical={false} />
                  <XAxis dataKey="day" tick={{ fontSize: 11 }} interval={1} /><YAxis tick={{ fontSize: 11 }} width={28} />
                  <Tooltip /><Legend />
                  <Area type="monotone" dataKey="total" name="All transactions" stroke="#0891B2" fill="url(#gt)" strokeWidth={2} />
                  <Area type="monotone" dataKey="flagged" name="Flagged" stroke="#FF7A1A" fill="url(#gf)" strokeWidth={2} />
                </AreaChart>
              </ResponsiveContainer>
            ) : <Loading />}
          </div>
        </section>

        <section className="card p-5">
          <h2 className="font-bold">Risk distribution</h2>
          <div className="h-64">
            <ResponsiveContainer>
              <PieChart>
                <Pie data={dist} dataKey="value" nameKey="name" innerRadius={55} outerRadius={85} paddingAngle={2}>
                  {dist.map((d) => <Cell key={d.name} fill={d.fill} />)}
                </Pie>
                <Tooltip /><Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </section>
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-5">
        <section className="card overflow-hidden lg:col-span-3">
          <div className="flex items-center justify-between p-5 pb-3">
            <h2 className="font-bold">Recent suspicious activity</h2>
            <Link to="/transactions" className="text-sm font-semibold text-brand-cyanDeep hover:underline">View all transactions</Link>
          </div>
          <div className="overflow-x-auto">
            {act.data?.recent_suspicious.length ? (
              <table className="w-full">
                <thead className="bg-mist-50"><tr><th className="th">Transaction</th><th className="th">Amount</th><th className="th">Score</th><th className="th">Risk</th><th className="th">Action</th><th className="th">Time</th></tr></thead>
                <tbody className="divide-y divide-mist-100">
                  {act.data.recent_suspicious.map((t) => (
                    <tr key={t.txn_id} className="hover:bg-mist-50">
                      <td className="td font-semibold">{t.txn_id}</td><td className="td">{money(t.amount)}</td>
                      <td className="td font-bold">{t.risk_score}</td><td className="td"><RiskBadge category={t.category} /></td>
                      <td className="td"><ActionBadge action={t.action} /></td><td className="td text-ink-500">{when(t.timestamp)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : <Empty title="No suspicious activity yet" hint="Run a scenario in the Simulation center to generate alerts." />}
          </div>
        </section>

        <section className="card p-5 lg:col-span-2">
          <h2 className="mb-3 flex items-center gap-2 font-bold"><Radio className="live-dot h-4 w-4 text-brand-orange" /> Live event feed</h2>
          <ul className="max-h-[22rem] space-y-3 overflow-y-auto pr-1">
            {(act.data?.feed || []).map((f, i) => (
              <li key={`${f.at}-${i}`} className="flex gap-3 text-sm">
                <span className={`mt-1.5 h-2.5 w-2.5 shrink-0 rounded-full ${FEED_CLS[f.severity] || FEED_CLS.info}`} />
                <div><div className="text-ink-900">{f.text}</div><div className="text-xs text-ink-500">{when(f.at)}</div></div>
              </li>
            ))}
            {act.data && !act.data.feed.length && <Empty title="No events yet" />}
          </ul>
        </section>
      </div>
    </>
  );
}
