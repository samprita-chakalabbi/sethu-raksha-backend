import { useEffect, useMemo, useState } from "react";
import { Dices, Loader2, ScanSearch } from "lucide-react";
import { Link } from "react-router-dom";
import { api, errMsg } from "../services/api";
import { PageHeader } from "../components/ui";
import RiskExplanation from "../components/RiskExplanation";

const blank = { sender_id: "", receiver_id: "", amount: "", location: "", device_id: "", sim_status: "NORMAL", pin_reset_recent: false, new_payee: "auto", persist: true };
const pick = (a) => a[Math.floor(Math.random() * a.length)];

export default function Engine() {
  const [form, setForm] = useState(blank);
  const [accounts, setAccounts] = useState([]);
  const [res, setRes] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => { api.accounts({ limit: 200 }).then((d) => setAccounts(d.items)).catch((e) => setError(errMsg(e))); }, []);
  const byId = useMemo(() => Object.fromEntries(accounts.map((a) => [a.account_id, a])), [accounts]);
  const set = (k, v) => setForm((p) => ({ ...p, [k]: v }));

  const setSender = (v) => {
    const a = byId[v.trim()];
    setForm((p) => ({ ...p, sender_id: v, ...(a ? { location: a.home_city, device_id: a.known_devices?.[0] || "" } : {}) }));
  };
  const generate = (kind) => {
    const normal = accounts.filter((a) => a.detected_role === "genuine");
    const s = pick(normal), r = pick(normal.filter((a) => a !== s));
    if (kind === "genuine") {
      setForm({ ...blank, sender_id: s.account_id, receiver_id: r.account_id, amount: Math.round(s.baseline_amount / 100) * 100, location: s.home_city, device_id: s.known_devices[0] });
    } else {
      const sus = accounts.find((a) => a.detected_role === "suspicious") || r;
      setForm({ ...blank, sender_id: s.account_id, receiver_id: sus.account_id, amount: Math.round((s.baseline_amount * 8) / 1000) * 1000, location: pick(["Delhi", "Kolkata", "Jaipur"]),
        device_id: "DEV-UNKNOWN-" + Math.floor(Math.random() * 900 + 100), sim_status: "RECENT_SWAP", pin_reset_recent: true, new_payee: "yes" });
    }
    setRes(null); setError("");
  };
  const submit = async (e) => {
    e.preventDefault();
    setBusy(true); setError("");
    try {
      setRes(await api.analyze({
        sender_id: form.sender_id.trim(), receiver_id: form.receiver_id.trim(), amount: Number(form.amount), location: form.location || null, device_id: form.device_id || null,
        sim_status: form.sim_status, pin_reset_recent: form.pin_reset_recent, new_payee: form.new_payee === "auto" ? null : form.new_payee === "yes", persist: form.persist,
      }));
    } catch (err) { setError(errMsg(err)); setRes(null); }
    finally { setBusy(false); }
  };

  return (
    <>
      <PageHeader title="Fraud detection engine" subtitle="Enter or generate a simulated transaction. The engine pulls the sender's stored telecom, device and credential events, then scores it.">
        <button className="btn-dark" onClick={() => generate("genuine")} disabled={!accounts.length}><Dices className="h-4 w-4" /> Generate genuine</button>
        <button className="btn-dark" onClick={() => generate("attack")} disabled={!accounts.length}><Dices className="h-4 w-4" /> Generate takeover attempt</button>
      </PageHeader>
      <div className="grid gap-5 xl:grid-cols-[minmax(0,420px)_1fr]">
        <form onSubmit={submit} className="card space-y-4 p-5">
          <datalist id="acc">{accounts.map((a) => <option key={a.account_id} value={a.account_id}>{a.alias}</option>)}</datalist>
          <div><label className="label" htmlFor="s">Sender account ID</label><input id="s" list="acc" required className="input" value={form.sender_id} onChange={(e) => setSender(e.target.value)} placeholder="AC-XXXXXXXXXX" /></div>
          <div><label className="label" htmlFor="r">Receiver account ID</label><input id="r" list="acc" required className="input" value={form.receiver_id} onChange={(e) => set("receiver_id", e.target.value)} placeholder="AC-XXXXXXXXXX" /></div>
          <div className="grid grid-cols-2 gap-3">
            <div><label className="label" htmlFor="a">Amount (₹)</label><input id="a" required type="number" min="1" step="1" className="input" value={form.amount} onChange={(e) => set("amount", e.target.value)} /></div>
            <div><label className="label" htmlFor="l">Location</label><input id="l" className="input" value={form.location} onChange={(e) => set("location", e.target.value)} placeholder="City" /></div>
          </div>
          <div><label className="label" htmlFor="d">Device ID</label><input id="d" className="input" value={form.device_id} onChange={(e) => set("device_id", e.target.value)} placeholder="Leave empty if unknown" /></div>
          <div className="grid grid-cols-3 gap-3">
            <div><label className="label" htmlFor="sim">SIM status</label><select id="sim" className="input" value={form.sim_status} onChange={(e) => set("sim_status", e.target.value)}><option value="NORMAL">Normal</option><option value="RECENT_SWAP">Swapped</option></select></div>
            <div><label className="label" htmlFor="pin">Recent PIN reset</label><select id="pin" className="input" value={String(form.pin_reset_recent)} onChange={(e) => set("pin_reset_recent", e.target.value === "true")}><option value="false">No</option><option value="true">Yes</option></select></div>
            <div><label className="label" htmlFor="np">New payee</label><select id="np" className="input" value={form.new_payee} onChange={(e) => set("new_payee", e.target.value)}><option value="auto">Auto-detect</option><option value="yes">Yes</option><option value="no">No</option></select></div>
          </div>
          <label className="flex items-center gap-2 text-sm text-ink-700"><input type="checkbox" checked={form.persist} onChange={(e) => set("persist", e.target.checked)} /> Save to transaction monitoring (creates alert and case if high risk)</label>
          {error && <p className="rounded-lg bg-red-50 p-3 text-sm text-red-800" role="alert">{error}</p>}
          <button className="btn-primary w-full py-3" disabled={busy}>{busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <ScanSearch className="h-4 w-4" />} Analyze transaction</button>
        </form>

        <section className="card p-5 sm:p-6">
          {!res ? (
            <div className="grid min-h-[22rem] place-items-center text-center text-ink-500">
              <div><ScanSearch className="mx-auto h-10 w-10 text-mist-300" /><p className="mt-3 font-semibold text-ink-700">No analysis yet</p><p className="mt-1 text-sm">Generate an example or fill in the form, then choose Analyze transaction.</p></div>
            </div>
          ) : (
            <>
              <RiskExplanation data={res} />
              <div className="mt-4 flex flex-wrap gap-3 text-sm">
                {res.transaction_id && <span className="rounded-lg bg-mist-100 px-3 py-1.5">Saved as <b>{res.transaction_id}</b></span>}
                {res.alert_id && <span className="rounded-lg bg-red-50 px-3 py-1.5 text-red-800">Alert <b>{res.alert_id}</b></span>}
                {res.case_id && <Link to="/cases" className="rounded-lg bg-cyan-50 px-3 py-1.5 text-cyan-900 hover:underline">Case <b>{res.case_id}</b></Link>}
              </div>
              <p className="mt-3 text-xs text-ink-500">{res.notice}</p>
            </>
          )}
        </section>
      </div>
    </>
  );
}
