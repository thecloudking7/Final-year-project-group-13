import React, { useCallback, useEffect, useState } from "react";
import { Shield, Users } from "lucide-react";
import ErrorBanner from "../components/ErrorBanner";
import LoadingSkeleton from "../components/LoadingSkeleton";
import { api } from "../services/api";

export default function AdminUsersTab() {
  const [users, setUsers] = useState([]);
  const [statusInfo, setStatusInfo] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [updatingId, setUpdatingId] = useState(null);

  const loadAdminData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [usersResp, statusResp] = await Promise.all([
        api.listAdminUsers(),
        api.getAdminStatus(),
      ]);
      setUsers(usersResp);
      setStatusInfo(statusResp);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAdminData();
  }, [loadAdminData]);

  async function handleRoleChange(userId, nextRole) {
    setUpdatingId(userId);
    setError("");
    try {
      const updated = await api.updateUserRole(userId, nextRole);
      setUsers((prev) => prev.map((u) => (u.id === userId ? updated : u)));
    } catch (err) {
      setError(err.message);
    } finally {
      setUpdatingId(null);
    }
  }

  if (loading) return <LoadingSkeleton rows={3} />;

  return (
    <div className="space-y-6">
      <ErrorBanner message={error} onRetry={loadAdminData} />

      {statusInfo && (
        <div className="rounded-2xl border border-slate-200/80 bg-white/85 p-5 dark:border-indigo-500/25 dark:bg-[#090f18]/90">
          <div className="flex items-center gap-2">
            <Shield className="h-4 w-4 text-bull" />
            <h2 className="font-mono text-sm font-bold uppercase tracking-wider">
              Admin ML Artifact Readiness ({statusInfo.available_artifacts.length} files)
            </h2>
          </div>
          <div className="mt-3 grid gap-3 sm:grid-cols-4">
            {Object.entries(statusInfo.module_readiness || {}).map(([mod, state]) => (
              <div
                key={mod}
                className="rounded-xl border border-slate-200/70 p-3 font-mono text-xs dark:border-indigo-500/20 dark:bg-[#05080c]/70"
              >
                <span className="block text-[10px] uppercase text-slate-400">{mod}</span>
                <span className="font-bold text-bull">{state}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="rounded-2xl border border-slate-200/80 bg-white/85 p-5 dark:border-indigo-500/25 dark:bg-[#090f18]/90">
        <div className="mb-4 flex items-center gap-2">
          <Users className="h-4 w-4 text-indigo-400" />
          <h3 className="text-base font-bold">Role-Based User Management ({users.length})</h3>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left font-mono text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-[10px] uppercase tracking-wider text-slate-500 dark:border-indigo-500/20">
                <th className="py-2 pr-4">ID</th>
                <th className="py-2 pr-4">Name</th>
                <th className="py-2 pr-4">Email</th>
                <th className="py-2 pr-4">Status</th>
                <th className="py-2">Role</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200/70 dark:divide-indigo-500/15">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="py-2.5 pr-4">{u.id}</td>
                  <td className="py-2.5 pr-4 font-semibold">{u.full_name}</td>
                  <td className="py-2.5 pr-4">{u.email}</td>
                  <td className="py-2.5 pr-4">
                    <span className="rounded bg-bull/15 px-2 py-0.5 text-[10px] text-emerald-700 dark:text-bull">
                      {u.is_active ? "ACTIVE" : "DISABLED"}
                    </span>
                  </td>
                  <td className="py-2.5">
                    <select
                      aria-label={`Role for ${u.email}`}
                      value={u.role}
                      disabled={updatingId === u.id}
                      onChange={(e) => handleRoleChange(u.id, e.target.value)}
                      className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs dark:border-indigo-500/30 dark:bg-[#05080c]"
                    >
                      <option value="analyst">analyst</option>
                      <option value="admin">admin</option>
                    </select>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
