import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { CheckCircle2, CircleAlert, Info, Loader2, Network, OctagonAlert, Play, RotateCcw, SmartphoneNfc } from "lucide-react";
import { api, errMsg } from "../services/api";
import { PageHeader, when } from "../components/ui";

const SEV = {
  safe: { icon: CheckCircle2, cls: "text-emerald-400 bg-emerald-400/10" }, info: { icon: Info, cls: "text-cyan-300 bg-cyan-300/10" },
  warn: { icon: CircleAlert, cls: "text-yellow-300 bg-yellow-300/10" }, critical: { icon: OctagonAlert, cls: "text-red-400 bg-red-400/10" },
};

export default function Simulation() {
  const [feed, setFeed] = useState([]);
  const [busy, setBusy] = useState("");
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState("");
  const timers = useRef([]);
  const end = useRef(null);
  useEffect(() => () => timers.current.forEach(clearTimeout), []);
  useEffect(() => { end.current?.scrollIntoView({ behavior: "smooth", block: "nearest" }); }, [feed.length]);

  const play = async (kind, fn) => {
    timers.current.forEach(clearTimeout); timers.current = [];
    setBusy(kind); setError(""); setSummary(null); setFeed([]);
    try {
      const res = await fn();
      res.steps.forEach((s, i) => timers.current.push(setTimeout(() => {
        setFeed((p) => [...p, s]);
        if (i === res.steps.length - 1) { setBusy(""); setSummary(res); }
      }, 900 * (i + 1))));
    } catch (e) { setError(errMsg(e)); setBusy(""); }
  };
  const reset = async () => {
    timers.current.forEach(clearTimeout);
    setBusy("reset"); setError("");
    try { const r = await api.simReset(); setFeed([]); setSummary({ reset: r.removed }); }
    catch (e) { setError(errMsg(e)); }
    finally { setBusy(""); }
  };

  return (
    <>
      <PageHeader title="Simulation center" subtitle="Each run writes real events, transactions, alerts and cases to the database. Nothing touches a real bank. The dashboard, cases and network pages update." />
      <div className="grid gap-4 md:grid-cols-2">
        <article className="card p-5">
          <SmartphoneNfc className="h-7 w-7 text-brand-orange" />
          <h2 className="mt-2 text-lg font-bold">Scenario 1: SIM-swap account takeover</h2>
          <p className="mt-1 text-sm text-ink-700">A normal customer. Then a SIM swap, a new device, a PIN reset and a ₹95,000 transfer to a new payee. The engine combines all four signals.</p>
          <button className="btn-primary mt-4" disabled={!!busy} onClick={() => play("sim", api.simSwap)}>{busy === "sim" ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />} Run SIM swap scenario</button>
        </article>
        <article className="card p-5">
          <Network className="h-7 w-7 text-brand-cyanDeep" />
          <h2 className="mt-2 text-lg font-bold">Scenario 2: Mule network detection</h2>
          <p className="mt-1 text-sm text-ink-700">Three victims pay two mules, who pass funds to a third mule and then a cash-out account. NetworkX finds the chain in the transaction graph.</p>
          <button className="btn-primary mt-4" disabled={!!busy} onClick={() => play("mule", api.simMule)}>{busy === "mule" ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />} Run mule network scenario</button>
        </article>
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-3">
        <button className="btn-dark" disabled={!!busy} onClick={reset}>{busy === "reset" ? <Loader2 className="h-4 w-4 animate-spin" /> : <RotateCcw className="h-4 w-4" />} Reset simulation</button>
        <span className="text-xs text-mist-300">Removes only simulation-created data. Needs the administrator account.</span>
      </div>
      {error && <p className="mt-3 rounded-lg bg-red-500/10 p-3 text-sm text-red-200" role="alert">{error}</p>}

      <section className="mt-5 rounded-2xl bg-navy-900 p-5 ring-1 ring-navy-700">
        <h2 className="mb-4 font-bold text-white">Event feed</h2>
        {!feed.length && !busy && <p className="py-8 text-center text-sm text-mist-300">{summary?.reset ? "Simulation data removed. Run a scenario to start again." : "No events yet. Run a scenario to watch it unfold step by step."}</p>}
        {busy && busy !== "reset" && !feed.length && <p className="flex items-center justify-center gap-2 py-8 text-sm text-mist-300"><Loader2 className="h-4 w-4 animate-spin" /> Preparing events</p>}
        <ol className="space-y-3">
          {feed.map((s) => { const { icon: I, cls } = SEV[s.severity] || SEV.info; return (
            <li key={s.step} className="feed-in flex gap-3 rounded-xl bg-navy-800/70 p-3">
              <span className={`grid h-9 w-9 shrink-0 place-items-center rounded-lg ${cls}`}><I className="h-5 w-5" /></span>
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-baseline justify-between gap-2"><h3 className="font-semibold text-white">{s.step}. {s.title}</h3><span className="text-xs text-mist-300">{when(s.timestamp)}</span></div>
                <p className="mt-0.5 text-sm text-mist-200">{s.detail}</p>
                {s.data?.factors && <div className="mt-2 flex flex-wrap gap-2">{s.data.factors.map((f) => <span key={f.key} className="rounded-full bg-navy-700 px-2.5 py-1 text-xs text-white">{f.name} {f.points > 0 ? "+" : ""}{f.points}</span>)}</div>}
              </div>
            </li>); })}
        </ol>
        <div ref={end} />
        {summary && !summary.reset && (
          <div className="feed-in mt-4 flex flex-wrap items-center gap-3 rounded-xl bg-brand-orange/10 p-4 text-sm text-orange-100 ring-1 ring-brand-orange/30">
            <span>Scenario complete. Risk {summary.risk_score}/100{summary.alert_id ? `, alert ${summary.alert_id}` : ""}{summary.case_id ? `, case ${summary.case_id}` : ""}.</span>
            <Link to="/cases" className="font-semibold text-white underline">Open cases</Link><Link to="/network" className="font-semibold text-white underline">View network</Link><Link to="/" className="font-semibold text-white underline">Dashboard</Link>
          </div>)}
        {summary?.reset && <p className="mt-3 text-sm text-mist-300">Removed {summary.reset.accounts} accounts, {summary.reset.transactions} transactions and {summary.reset.cases} cases.</p>}
      </section>
    </>
  );
}
