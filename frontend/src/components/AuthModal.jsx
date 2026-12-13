import React, { useState } from "react";
import { X } from "lucide-react";
import { api, setStoredSession } from "../services/api";

export default function AuthModal({ open, onClose, onSuccess }) {
  const [authMode, setAuthMode] = useState("login");
  const [email, setEmail] = useState("analyst@finsight.ai");
  const [fullName, setFullName] = useState("FinSight Analyst");
  const [password, setPassword] = useState("AnalystPass123!");
  const [role, setRole] = useState("analyst");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  if (!open) return null;

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      if (authMode === "register") {
        await api.register({ email, full_name: fullName, password, role });
      }
      const tokenResp = await api.login({ email, password });
      setStoredSession(tokenResp);
      onSuccess({ email: tokenResp.email, role: tokenResp.role });
      onClose();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
      <div className="relative w-full max-w-md rounded-2xl border border-indigo-500/30 bg-white p-6 shadow-2xl dark:bg-[#0a1019]">
        <button
          type="button"
          onClick={onClose}
          aria-label="Close login modal"
          className="absolute right-4 top-4 rounded-lg p-1 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800"
        >
          <X className="h-4 w-4" />
        </button>

        <div className="mb-4 flex items-center justify-between pr-6">
          <h2 className="font-mono text-base font-bold uppercase tracking-wider">
            {authMode === "login" ? "Terminal Access" : "Create Account"}
          </h2>
          <button
            type="button"
            onClick={() => setAuthMode((m) => (m === "login" ? "register" : "login"))}
            className="font-mono text-[11px] uppercase tracking-wider text-indigo-600 hover:underline dark:text-bull"
          >
            {authMode === "login" ? "Register" : "Sign In"}
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3">
          {authMode === "register" && (
            <>
              <div>
                <label className="block font-mono text-[10px] uppercase tracking-widest text-slate-500">
                  Full Name
                </label>
                <input
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  required
                  className="mt-1 w-full rounded-lg border border-slate-300 bg-transparent px-3 py-2 text-sm dark:border-indigo-500/30"
                />
              </div>
              <div>
                <label className="block font-mono text-[10px] uppercase tracking-widest text-slate-500">
                  Role
                </label>
                <select
                  value={role}
                  onChange={(e) => setRole(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-indigo-500/30 dark:bg-[#05080c]"
                >
                  <option value="analyst">Analyst</option>
                  <option value="admin">Admin</option>
                </select>
              </div>
            </>
          )}

          <div>
            <label className="block font-mono text-[10px] uppercase tracking-widest text-slate-500">
              Email
            </label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              className="mt-1 w-full rounded-lg border border-slate-300 bg-transparent px-3 py-2 text-sm dark:border-indigo-500/30"
            />
          </div>

          <div>
            <label className="block font-mono text-[10px] uppercase tracking-widest text-slate-500">
              Password
            </label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              minLength={8}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-transparent px-3 py-2 text-sm dark:border-indigo-500/30"
            />
          </div>

          {error && <p className="font-mono text-xs text-bear">{error}</p>}

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-lg border border-bull/50 bg-bull/15 px-4 py-2 font-mono text-xs font-semibold uppercase tracking-widest text-emerald-700 hover:bg-bull/25 dark:text-bull disabled:opacity-50"
          >
            {loading
              ? "Authenticating..."
              : authMode === "login"
              ? "Authenticate JWT"
              : "Register & Authenticate"}
          </button>
        </form>
      </div>
    </div>
  );
}
