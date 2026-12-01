import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { Loader2, LogIn } from "lucide-react";
import { useAuth } from "../hooks/useAuth";
import { errMsg } from "../services/api";
import { Logo } from "../components/Layout";

const DEMO = [
  { label: "Administrator", email: "admin@setu-raksha.demo", password: "Admin@123", note: "Can reset the simulation" },
  { label: "Fraud analyst", email: "analyst@setu-raksha.demo", password: "Analyst@123", note: "Reviews alerts and cases" },
];

export default function Login() {
  const { user, login } = useAuth();
  const nav = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  if (user && localStorage.getItem("sr_token")) return <Navigate to="/" replace />;

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true); setError("");
    try { await login(email.trim(), password); nav("/"); }
    catch (err) { setError(errMsg(err)); }
    finally { setBusy(false); }
  };

  return (
    <div className="grid min-h-screen lg:grid-cols-[1.1fr_1fr]">
      <section className="relative hidden overflow-hidden bg-navy-900 p-12 lg:flex lg:flex-col lg:justify-between">
        <Logo />
        <svg viewBox="0 0 600 260" className="pointer-events-none absolute inset-x-0 top-1/3 w-full opacity-90" aria-hidden="true">
          <path d="M0 200h600" stroke="#22D3EE" strokeWidth="3" />
          <path d="M70 200V70M530 200V70" stroke="#fff" strokeWidth="5" strokeLinecap="round" />
          <path d="M70 70Q300 250 530 70" fill="none" stroke="#FF7A1A" strokeWidth="4" />
          {Array.from({ length: 13 }).map((_, i) => {
            const x = 70 + (i + 1) * (460 / 14);
            const t = (x - 70) / 460;
            const y = 70 + 4 * 90 * t * (1 - t) * 1.0 + 0;
            return <path key={i} d={`M${x} ${y} V200`} stroke="#FF7A1A" strokeOpacity=".55" strokeWidth="2" />;
          })}
        </svg>
        <div className="relative z-10 max-w-md">
          <h2 className="text-4xl font-extrabold leading-tight text-white">Stop the transfer before the money leaves the bridge.</h2>
          <p className="mt-4 text-mist-300">
            Setu-Raksha links SIM-swap, device, PIN-reset and payment signals with mule-network analysis to score every transaction in real time.
          </p>
        </div>
      </section>

      <section className="flex items-center justify-center p-6">
        <div className="w-full max-w-md">
          <div className="mb-8 lg:hidden"><Logo /></div>
          <h1 className="text-2xl font-bold text-white">Sign in to the control room</h1>
          <p className="mt-1 text-sm text-mist-300">Use a demo account below. All data is synthetic.</p>

          <form onSubmit={submit} className="card mt-6 space-y-4 p-6">
            <div>
              <label className="label" htmlFor="email">Email</label>
              <input id="email" className="input" type="email" autoComplete="username" required value={email} onChange={(e) => setEmail(e.target.value)} />
            </div>
            <div>
              <label className="label" htmlFor="pw">Password</label>
              <input id="pw" className="input" type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} />
            </div>
            {error && <p className="rounded-lg bg-red-50 p-3 text-sm text-red-800" role="alert">{error}</p>}
            <button className="btn-primary w-full" disabled={busy}>
              {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <LogIn className="h-4 w-4" />} Sign in
            </button>
          </form>

          <div className="mt-5 grid gap-3 sm:grid-cols-2">
            {DEMO.map((d) => (
              <button key={d.email} type="button" onClick={() => { setEmail(d.email); setPassword(d.password); }}
                className="rounded-xl border border-navy-700 bg-navy-800/60 p-3 text-left transition-colors hover:border-brand-cyan">
                <div className="text-sm font-semibold text-white">{d.label}</div>
                <div className="text-xs text-mist-300">{d.email}</div>
                <div className="mt-1 text-xs text-brand-cyan">{d.note}. Click to fill.</div>
              </button>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
