import React from "react";
import { Activity, LogIn, LogOut, Moon, ShieldCheck, Sun } from "lucide-react";

const BASE_NAV_ITEMS = [
  { id: "dashboard", label: "Dashboard" },
  { id: "fraud", label: "Fraud" },
  { id: "stocks", label: "Stocks" },
  { id: "risk", label: "Risk" },
  { id: "business", label: "Business" },
  { id: "explainability", label: "Explainability" },
];

export default function Navbar({
  activeTab,
  onSelectTab,
  darkMode,
  onToggleDark,
  user,
  onOpenLogin,
  onLogout,
}) {
  const navItems =
    user?.role === "admin"
      ? [...BASE_NAV_ITEMS, { id: "users", label: "Users" }]
      : BASE_NAV_ITEMS;
  return (
    <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/85 backdrop-blur-md dark:border-indigo-500/20 dark:bg-[#05080c]/90">
      <div className="mx-auto flex max-w-[1600px] flex-wrap items-center justify-between gap-3 px-4 py-2.5 sm:px-6">
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => onSelectTab("dashboard")}
            className="flex items-center gap-2.5 text-left"
          >
            <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-bull/40 bg-bull/10 text-bull shadow-neon-bull">
              <Activity className="h-4 w-4" />
            </div>
            <div>
              <span className="font-mono text-sm font-bold tracking-wider text-slate-900 dark:text-white">
                FINSIGHT<span className="text-bull">.AI</span>
              </span>
              <span className="block font-mono text-[9px] uppercase tracking-[0.22em] text-slate-500 dark:text-indigo-300/70">
                Sentiment Terminal
              </span>
            </div>
          </button>

          <nav className="ml-2 hidden md:flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-100/70 p-1 dark:border-indigo-500/20 dark:bg-[#0b111c]/80">
            {navItems.map((item) => {
              const active = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => onSelectTab(item.id)}
                  className={`rounded-md px-3 py-1 font-mono text-xs uppercase tracking-wider transition-all ${
                    active
                      ? "bg-slate-900 text-white shadow dark:bg-bull/15 dark:text-bull dark:border dark:border-bull/40"
                      : "text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white"
                  }`}
                >
                  {item.label}
                </button>
              );
            })}
          </nav>
        </div>

        <div className="flex items-center gap-2.5">
          {user && (
            <div className="hidden sm:flex items-center gap-2 rounded-full border border-slate-200 bg-slate-100 px-3 py-1 font-mono text-[11px] dark:border-indigo-500/25 dark:bg-[#0b111c]">
              <ShieldCheck className="h-3.5 w-3.5 text-bull" />
              <span className="text-slate-700 dark:text-slate-200">{user.email}</span>
              <span className="rounded bg-indigo-500/15 px-1.5 py-0.5 text-[10px] uppercase text-indigo-600 dark:text-indigo-300">
                {user.role}
              </span>
            </div>
          )}

          <button
            type="button"
            onClick={onToggleDark}
            aria-label="Toggle dark mode"
            className="rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-100 dark:border-indigo-500/25 dark:bg-[#0b111c] dark:text-slate-300 dark:hover:border-indigo-400/50"
          >
            {darkMode ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>

          {user ? (
            <button
              type="button"
              onClick={onLogout}
              className="flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 font-mono text-xs uppercase tracking-wider text-slate-700 hover:bg-slate-100 dark:border-indigo-500/25 dark:bg-[#0b111c] dark:text-slate-200 dark:hover:border-bear/50"
            >
              <LogOut className="h-3.5 w-3.5" />
              Logout
            </button>
          ) : (
            <button
              type="button"
              onClick={onOpenLogin}
              className="flex items-center gap-1.5 rounded-lg border border-bull/40 bg-bull/10 px-3 py-1.5 font-mono text-xs uppercase tracking-wider text-emerald-700 hover:bg-bull/20 dark:text-bull dark:shadow-neon-bull"
            >
              <LogIn className="h-3.5 w-3.5" />
              Login
            </button>
          )}
        </div>
      </div>

      {/* Mobile module nav */}
      <div className="flex md:hidden items-center gap-1 overflow-x-auto border-t border-slate-200/70 px-4 py-1.5 dark:border-indigo-500/15">
        {navItems.map((item) => {
          const active = activeTab === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => onSelectTab(item.id)}
              className={`shrink-0 rounded px-2.5 py-1 font-mono text-[11px] uppercase tracking-wider ${
                active
                  ? "bg-slate-900 text-white dark:bg-bull/15 dark:text-bull"
                  : "text-slate-500 dark:text-slate-400"
              }`}
            >
              {item.label}
            </button>
          );
        })}
      </div>
    </header>
  );
}
