import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { LayoutDashboard, ListTree, ShieldAlert, Share2, FolderKanban, BarChart3, FlaskConical, LogOut, Menu, X } from "lucide-react";
import { useAuth } from "../hooks/useAuth";

const NAV = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/transactions", label: "Transactions", icon: ListTree },
  { to: "/engine", label: "Detection engine", icon: ShieldAlert },
  { to: "/network", label: "Mule network", icon: Share2 },
  { to: "/cases", label: "Cases", icon: FolderKanban },
  { to: "/analytics", label: "Analytics", icon: BarChart3 },
  { to: "/simulation", label: "Simulation center", icon: FlaskConical },
];

export const Logo = ({ light = true }) => (
  <div className="flex items-center gap-3">
    <svg viewBox="0 0 40 40" className="h-9 w-9" aria-hidden="true">
      <rect width="40" height="40" rx="10" fill="#12214A" />
      <path d="M5 27h30" stroke="#22D3EE" strokeWidth="2.4" strokeLinecap="round" />
      <path d="M9 27V15M31 27V15" stroke="#fff" strokeWidth="2.4" strokeLinecap="round" />
      <path d="M9 15Q20 28 31 15" fill="none" stroke="#FF7A1A" strokeWidth="2.4" strokeLinecap="round" />
      <path d="M15 21v6M20 23v4M25 21v6" stroke="#FF7A1A" strokeWidth="1.6" strokeLinecap="round" />
    </svg>
    <div className="leading-tight">
      <div className={`text-[15px] font-extrabold tracking-wide ${light ? "text-white" : "text-ink-900"}`}>SETU-RAKSHA</div>
      <div className={`text-[11px] ${light ? "text-mist-300" : "text-ink-500"}`}>AI-Powered Fraud Intelligence Platform</div>
    </div>
  </div>
);

export default function Layout() {
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const nav = useNavigate();
  const side = (
    <div className="flex h-full flex-col bg-navy-900 px-4 py-5">
      <div className="px-1"><Logo /></div>
      <nav className="mt-8 flex-1 space-y-1">
        {NAV.map(({ to, label, icon: Icon, end }) => (
          <NavLink key={to} to={to} end={end} onClick={() => setOpen(false)}
            className={({ isActive }) => `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${isActive ? "bg-navy-700 text-white shadow-[inset_3px_0_0_#FF7A1A]" : "text-mist-300 hover:bg-navy-800 hover:text-white"}`}>
            <Icon className="h-[18px] w-[18px]" /> {label}
          </NavLink>
        ))}
      </nav>
      <div className="rounded-xl bg-navy-800 p-3 text-xs text-mist-300">
        <div className="font-semibold text-white">{user?.full_name}</div>
        <div className="mb-3 capitalize">{user?.role}</div>
        <button className="flex items-center gap-2 text-mist-200 hover:text-white" onClick={() => { logout(); nav("/login"); }}>
          <LogOut className="h-4 w-4" /> Sign out
        </button>
      </div>
    </div>
  );
  return (
    <div className="min-h-screen lg:pl-64">
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 lg:block">{side}</aside>
      {open && (
        <div className="fixed inset-0 z-40 lg:hidden" onClick={() => setOpen(false)}>
          <div className="absolute inset-0 bg-navy-950/70" />
          <div className="relative h-full w-64" onClick={(e) => e.stopPropagation()}>{side}</div>
        </div>
      )}
      <header className="sticky top-0 z-20 flex items-center justify-between border-b border-navy-800 bg-navy-950/90 px-4 py-3 backdrop-blur lg:px-8">
        <button className="rounded-lg p-2 text-white hover:bg-navy-800 lg:hidden" onClick={() => setOpen(!open)} aria-label="Menu">
          {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
        <div className="ml-auto flex items-center gap-2 rounded-full bg-amber-400/10 px-3 py-1 text-xs font-medium text-amber-200 ring-1 ring-amber-300/30">
          <span className="live-dot h-2 w-2 rounded-full bg-amber-300" /> Simulation mode: synthetic data, no real transfers
        </div>
      </header>
      <main className="mx-auto max-w-7xl p-4 lg:p-8"><Outlet /></main>
    </div>
  );
}
