import React, { useEffect, useState } from "react";
import Navbar from "./components/Navbar";
import AuthModal from "./components/AuthModal";
import MarketDashboard from "./pages/MarketDashboard";
import FraudTab from "./pages/FraudTab";
import StocksTab from "./pages/StocksTab";
import RiskTab from "./pages/RiskTab";
import BusinessTab from "./pages/BusinessTab";
import ExplainabilityTab from "./pages/ExplainabilityTab";
import AdminUsersTab from "./pages/AdminUsersTab";
import { clearStoredSession, getStoredUser } from "./services/api";

export default function App() {
  const [darkMode, setDarkMode] = useState(() => {
    const saved = localStorage.getItem("finsight_theme");
    return saved ? saved === "dark" : true;
  });
  const [activeTab, setActiveTab] = useState("dashboard");
  const [user, setUser] = useState(() => getStoredUser());
  const [loginOpen, setLoginOpen] = useState(false);

  useEffect(() => {
    const root = document.documentElement;
    if (darkMode) {
      root.classList.add("dark");
      localStorage.setItem("finsight_theme", "dark");
    } else {
      root.classList.remove("dark");
      localStorage.setItem("finsight_theme", "light");
    }
  }, [darkMode]);

  function handleLogout() {
    clearStoredSession();
    setUser(null);
  }

  return (
    <div className="flex min-h-screen flex-col bg-slate-50 text-slate-900 dark:bg-[#05080c] dark:text-slate-100 transition-colors">
      <Navbar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        darkMode={darkMode}
        onToggleDark={() => setDarkMode((prev) => !prev)}
        user={user}
        onOpenLogin={() => setLoginOpen(true)}
        onLogout={handleLogout}
      />

      <main className="mx-auto w-full max-w-[1600px] flex-1 px-4 py-4 sm:px-6">
        {activeTab === "dashboard" && <MarketDashboard darkMode={darkMode} />}

        {activeTab !== "dashboard" && !user && (
          <div className="mx-auto mt-10 max-w-md rounded-2xl border border-indigo-500/25 bg-white/85 p-6 text-center backdrop-blur-md dark:bg-[#090f18]">
            <p className="font-mono text-xs uppercase tracking-widest text-indigo-400">
              JWT Authentication Required
            </p>
            <h2 className="mt-2 text-lg font-bold">Sign in to access {activeTab.toUpperCase()}</h2>
            <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
              Analyst or Admin JWT credentials are required for protected inference routers.
            </p>
            <button
              type="button"
              onClick={() => setLoginOpen(true)}
              className="mt-4 rounded-lg border border-bull/50 bg-bull/15 px-5 py-2 font-mono text-xs font-semibold uppercase tracking-widest text-emerald-700 hover:bg-bull/25 dark:text-bull"
            >
              Open Terminal Login
            </button>
          </div>
        )}

        {activeTab === "fraud" && user && <FraudTab />}
        {activeTab === "stocks" && user && <StocksTab />}
        {activeTab === "risk" && user && <RiskTab />}
        {activeTab === "business" && user && <BusinessTab />}
        {activeTab === "explainability" && user && <ExplainabilityTab />}
        {activeTab === "users" && user?.role === "admin" && <AdminUsersTab />}
      </main>

      <footer className="border-t border-slate-200/70 px-4 py-3 text-center font-mono text-[11px] text-slate-500 dark:border-indigo-500/15 dark:text-slate-400">
        Predictions are informational, not financial advice.
      </footer>

      <AuthModal
        open={loginOpen}
        onClose={() => setLoginOpen(false)}
        onSuccess={(loggedInUser) => setUser(loggedInUser)}
      />
    </div>
  );
}
