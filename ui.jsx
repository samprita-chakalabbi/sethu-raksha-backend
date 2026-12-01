import { Loader2, AlertTriangle, Inbox, X } from "lucide-react";

export const CAT = {
  LOW: { label: "Low", cls: "bg-emerald-100 text-emerald-800", hex: "#16A34A" },
  MEDIUM: { label: "Medium", cls: "bg-yellow-100 text-yellow-800", hex: "#EAB308" },
  HIGH: { label: "High", cls: "bg-orange-100 text-orange-800", hex: "#F97316" },
  CRITICAL: { label: "Critical", cls: "bg-red-100 text-red-800", hex: "#DC2626" },
};
export const ACTION_CLS = {
  ALLOW: "bg-emerald-50 text-emerald-800 ring-emerald-200",
  "STEP-UP": "bg-yellow-50 text-yellow-800 ring-yellow-200",
  HOLD: "bg-orange-50 text-orange-800 ring-orange-200",
  BLOCK: "bg-red-50 text-red-800 ring-red-200",
};

export const money = (n) =>
  new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 }).format(n || 0);
export const compact = (n) =>
  n >= 1e7 ? `₹${(n / 1e7).toFixed(1)}Cr` : n >= 1e5 ? `₹${(n / 1e5).toFixed(1)}L` : n >= 1e3 ? `₹${(n / 1e3).toFixed(0)}k` : `₹${Math.round(n || 0)}`;
export const when = (iso) =>
  iso ? new Date(iso).toLocaleString("en-IN", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" }) : "-";

export const RiskBadge = ({ category }) => (
  <span className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-semibold ${CAT[category]?.cls || ""}`}>
    {CAT[category]?.label || category}
  </span>
);
export const ActionBadge = ({ action }) => (
  <span className={`inline-flex rounded-md px-2 py-0.5 text-xs font-bold ring-1 ring-inset ${ACTION_CLS[action] || ""}`}>{action}</span>
);

export const PageHeader = ({ title, subtitle, children }) => (
  <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
    <div>
      <h1 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">{title}</h1>
      {subtitle && <p className="mt-1 max-w-2xl text-sm text-mist-300">{subtitle}</p>}
    </div>
    <div className="flex flex-wrap items-center gap-2">{children}</div>
  </div>
);

export const Loading = ({ label = "Loading data" }) => (
  <div className="flex items-center justify-center gap-2 py-16 text-sm text-mist-300" role="status">
    <Loader2 className="h-4 w-4 animate-spin" /> {label}
  </div>
);
export const ErrorBox = ({ message, onRetry }) => (
  <div className="flex flex-wrap items-center gap-3 rounded-xl border border-red-300/40 bg-red-500/10 p-4 text-sm text-red-100" role="alert">
    <AlertTriangle className="h-4 w-4 shrink-0" /> <span className="flex-1">{message}</span>
    {onRetry && <button className="btn bg-white/10 text-white hover:bg-white/20" onClick={() => onRetry()}>Try again</button>}
  </div>
);
export const Empty = ({ title, hint, action }) => (
  <div className="flex flex-col items-center gap-2 py-12 text-center text-ink-500">
    <Inbox className="h-8 w-8 text-mist-300" />
    <p className="font-semibold text-ink-700">{title}</p>
    {hint && <p className="max-w-sm text-sm">{hint}</p>}
    {action}
  </div>
);

export function StatCard({ icon: Icon, label, value, sub, tone = "text-ink-900", accent = "bg-mist-100 text-ink-700" }) {
  return (
    <div className="card p-4">
      <div className="flex items-center gap-2 text-sm font-medium text-ink-500">
        <span className={`grid h-8 w-8 place-items-center rounded-lg ${accent}`}><Icon className="h-4 w-4" /></span>
        {label}
      </div>
      <div className={`mt-3 text-2xl font-bold sm:text-3xl ${tone}`}>{value}</div>
      {sub && <div className="mt-1 text-xs text-ink-500">{sub}</div>}
    </div>
  );
}

export function Drawer({ open, onClose, title, children, wide }) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-navy-950/70 backdrop-blur-sm" onClick={onClose}>
      <aside
        className={`h-full w-full overflow-y-auto bg-mist-50 text-ink-900 shadow-2xl ${wide ? "max-w-2xl" : "max-w-xl"}`}
        onClick={(e) => e.stopPropagation()} role="dialog" aria-label={title}
      >
        <div className="sticky top-0 z-10 flex items-center justify-between border-b border-mist-200 bg-white px-5 py-4">
          <h2 className="text-lg font-bold">{title}</h2>
          <button className="rounded-lg p-1.5 hover:bg-mist-100" onClick={onClose} aria-label="Close"><X className="h-5 w-5" /></button>
        </div>
        <div className="p-5">{children}</div>
      </aside>
    </div>
  );
}
