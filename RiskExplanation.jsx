import { useEffect, useState } from "react";
import { CAT, ActionBadge, RiskBadge } from "./ui";

/** The signature element: a score dial that fills on arrival, then a factor-by-factor breakdown. */
export function ScoreDial({ score = 0, category = "LOW", size = 200 }) {
  const [v, setV] = useState(0);
  useEffect(() => { const id = requestAnimationFrame(() => setV(score)); return () => cancelAnimationFrame(id); }, [score]);
  const r = 78, c = 2 * Math.PI * r, arc = 0.75;
  const color = CAT[category]?.hex || "#16A34A";
  return (
    <div className="relative" style={{ width: size, height: size }}>
      <svg viewBox="0 0 200 200" className="h-full w-full -rotate-[225deg]">
        <circle cx="100" cy="100" r={r} fill="none" stroke="#E3E8F2" strokeWidth="14" strokeLinecap="round" strokeDasharray={`${c * arc} ${c}`} />
        <circle cx="100" cy="100" r={r} fill="none" stroke={color} strokeWidth="14" strokeLinecap="round"
          strokeDasharray={`${c * arc * (v / 100)} ${c}`} style={{ transition: "stroke-dasharray 900ms cubic-bezier(.2,.8,.2,1)" }} />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-5xl font-extrabold leading-none" style={{ color }}>{Math.round(score)}</span>
        <span className="mt-1 text-xs font-medium text-ink-500">out of 100</span>
      </div>
    </div>
  );
}

export default function RiskExplanation({ data }) {
  if (!data) return null;
  const factors = [...(data.factors || [])].sort((a, b) => b.points - a.points);
  const maxPts = Math.max(30, ...factors.map((f) => Math.abs(f.points)));
  const b = data.blend || {};
  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center gap-6">
        <ScoreDial score={data.risk_score ?? 0} category={data.category} />
        <div className="min-w-[200px] flex-1 space-y-3">
          <div className="flex items-center gap-2"><RiskBadge category={data.category} /><ActionBadge action={data.action} /></div>
          {data.action_description && <p className="text-sm text-ink-700">{data.action_description}</p>}
          <div className="grid grid-cols-2 gap-2 text-center">
            <div className="card-soft p-2"><div className="text-xl font-bold">{data.rule_score}</div><div className="text-xs text-ink-500">Rule score (weight {b.rule_weight})</div></div>
            <div className="card-soft p-2"><div className="text-xl font-bold">{data.ml_score}</div><div className="text-xs text-ink-500">XGBoost score (weight {b.ml_weight})</div></div>
          </div>
        </div>
      </div>

      <div>
        <h3 className="mb-2 text-sm font-bold">Top contributing factors</h3>
        {factors.length === 0 && <p className="text-sm text-ink-500">No risk signals fired.</p>}
        <ul className="space-y-2">
          {factors.map((f) => (
            <li key={f.key} className="card-soft p-3">
              <div className="flex items-center justify-between gap-2 text-sm">
                <span className="font-semibold">{f.name}</span>
                <span className={`font-bold ${f.points < 0 ? "text-emerald-700" : "text-brand-orange"}`}>{f.points > 0 ? "+" : ""}{f.points}</span>
              </div>
              <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-white">
                <div className={`h-full rounded-full ${f.points < 0 ? "bg-emerald-500" : "bg-brand-orange"}`} style={{ width: `${(Math.abs(f.points) / maxPts) * 100}%` }} />
              </div>
              <p className="mt-1.5 text-xs text-ink-500">{f.detail} <span className="text-ink-500/80">(source: {f.source})</span></p>
            </li>
          ))}
        </ul>
      </div>

      {data.ml_factors?.length > 0 && (
        <div>
          <h3 className="mb-2 text-sm font-bold">What the XGBoost model weighed most</h3>
          <ul className="flex flex-wrap gap-2">
            {data.ml_factors.map((m) => (
              <li key={m.feature} className="rounded-full bg-cyan-50 px-3 py-1 text-xs font-medium text-cyan-900 ring-1 ring-cyan-200">
                {m.label} (+{m.contribution})
              </li>
            ))}
          </ul>
        </div>
      )}
      <p className="rounded-lg bg-mist-100 p-3 text-xs text-ink-700">
        {b.formula}{b.baseline_discount ? ` | baseline discount applied: -${b.baseline_discount}` : ""}. The model is trained on synthetic data, not real bank fraud data.
      </p>
    </div>
  );
}
