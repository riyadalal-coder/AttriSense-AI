import { useEffect, useState } from "react";
import { CheckCircle2, KeyRound, Shield, Sliders, User } from "lucide-react";
import api from "../services/api";
import { useAuth } from "../context/AuthContext";

export default function ProfilePage() {
  const { user } = useAuth();
  const [pwForm, setPwForm] = useState({ current_password: "", new_password: "" });
  const [pwMsg, setPwMsg] = useState({ type: "", text: "" });
  const [thresholds, setThresholds] = useState({
    low_risk_threshold: 0.35,
    high_risk_threshold: 0.65,
    decision_threshold: 0.5,
  });
  const [threshMsg, setThreshMsg] = useState({ type: "", text: "" });
  const [auditLogs, setAuditLogs] = useState([]);

  useEffect(() => {
    api.get("/api/model/thresholds").then((r) => setThresholds(r.data)).catch(() => {});
    if (user?.role === "Admin") {
      api.get("/api/auth/audit-logs").then((r) => setAuditLogs(r.data)).catch(() => {});
    }
  }, [user]);

  const handlePasswordChange = async (e) => {
    e.preventDefault();
    setPwMsg({ type: "", text: "" });
    try {
      const res = await api.post("/api/auth/change-password", pwForm);
      setPwMsg({ type: "success", text: res.data.message });
      setPwForm({ current_password: "", new_password: "" });
    } catch (err) {
      setPwMsg({ type: "error", text: err.response?.data?.detail || "Failed to update password." });
    }
  };

  const handleSaveThresholds = async (e) => {
    e.preventDefault();
    setThreshMsg({ type: "", text: "" });
    try {
      const res = await api.put("/api/model/thresholds", {
        low_risk_threshold: Number(thresholds.low_risk_threshold),
        high_risk_threshold: Number(thresholds.high_risk_threshold),
        decision_threshold: Number(thresholds.decision_threshold),
      });
      setThresholds(res.data);
      setThreshMsg({ type: "success", text: "Risk thresholds updated for future predictions." });
    } catch (err) {
      setThreshMsg({ type: "error", text: err.response?.data?.detail || "Failed to save thresholds." });
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Profile & Settings</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Manage your account security and configurable risk thresholds.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* User Profile Card */}
        <div className="card-surface p-6 space-y-5">
          <div className="flex items-center gap-3">
            <div className="w-11 h-11 rounded-full bg-navy-700 text-white flex items-center justify-center font-bold text-lg">
              {user?.name?.charAt(0)?.toUpperCase()}
            </div>
            <div>
              <h2 className="text-lg font-semibold">{user?.name}</h2>
              <p className="text-sm text-slate-500 dark:text-slate-400">{user?.email}</p>
            </div>
            <span className="ml-auto inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium bg-teal-50 dark:bg-teal-900/30 text-teal-700 dark:text-teal-300">
              <Shield className="w-3.5 h-3.5" />
              {user?.role}
            </span>
          </div>

          <hr className="border-slate-200 dark:border-slate-800" />

          <form onSubmit={handlePasswordChange} className="space-y-4">
            <h3 className="text-sm font-semibold flex items-center gap-2">
              <KeyRound className="w-4 h-4 text-teal-600" />
              Change Password
            </h3>
            {pwMsg.text && (
              <div
                className={`p-3 rounded-lg text-sm ${
                  pwMsg.type === "success"
                    ? "bg-emerald-50 text-emerald-700 dark:bg-emerald-900/20 dark:text-emerald-300"
                    : "bg-red-50 text-red-700 dark:bg-red-900/20 dark:text-red-300"
                }`}
              >
                {pwMsg.text}
              </div>
            )}
            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-400 mb-1">
                Current Password
              </label>
              <input
                type="password"
                required
                value={pwForm.current_password}
                onChange={(e) => setPwForm({ ...pwForm, current_password: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-400 mb-1">
                New Password (min 6 characters)
              </label>
              <input
                type="password"
                required
                minLength={6}
                value={pwForm.new_password}
                onChange={(e) => setPwForm({ ...pwForm, new_password: e.target.value })}
                className="input-field"
              />
            </div>
            <button type="submit" className="btn-primary">
              Update Password
            </button>
          </form>
        </div>

        {/* Configurable Risk Thresholds */}
        <div className="card-surface p-6 space-y-4">
          <div className="flex items-center gap-2">
            <Sliders className="w-5 h-5 text-teal-600" />
            <h2 className="text-lg font-semibold">Risk Category Thresholds</h2>
          </div>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Configure how predicted attrition probabilities map to Low, Medium, and High risk categories.
            {user?.role !== "Admin" && " (Admin privileges required to modify.)"}
          </p>

          {threshMsg.text && (
            <div
              className={`p-3 rounded-lg text-sm flex items-center gap-2 ${
                threshMsg.type === "success"
                  ? "bg-emerald-50 text-emerald-700 dark:bg-emerald-900/20 dark:text-emerald-300"
                  : "bg-red-50 text-red-700 dark:bg-red-900/20 dark:text-red-300"
              }`}
            >
              <CheckCircle2 className="w-4 h-4" />
              {threshMsg.text}
            </div>
          )}

          <form onSubmit={handleSaveThresholds} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-400 mb-1">
                Low Risk Upper Bound (below this = Low Risk)
              </label>
              <input
                type="number"
                step="0.01"
                min="0.05"
                max="0.50"
                disabled={user?.role !== "Admin"}
                value={thresholds.low_risk_threshold}
                onChange={(e) => setThresholds({ ...thresholds, low_risk_threshold: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-400 mb-1">
                High Risk Lower Bound (at or above this = High Risk)
              </label>
              <input
                type="number"
                step="0.01"
                min="0.50"
                max="0.95"
                disabled={user?.role !== "Admin"}
                value={thresholds.high_risk_threshold}
                onChange={(e) => setThresholds({ ...thresholds, high_risk_threshold: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-400 mb-1">
                Leave/Stay Decision Cutoff
              </label>
              <input
                type="number"
                step="0.01"
                min="0.10"
                max="0.90"
                disabled={user?.role !== "Admin"}
                value={thresholds.decision_threshold}
                onChange={(e) => setThresholds({ ...thresholds, decision_threshold: e.target.value })}
                className="input-field"
              />
            </div>
            {user?.role === "Admin" && (
              <button type="submit" className="btn-teal">
                Save Thresholds
              </button>
            )}
          </form>
        </div>
      </div>

      {/* Audit Logs for Admin */}
      {user?.role === "Admin" && (
        <div className="card-surface p-6 space-y-4">
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <User className="w-5 h-5 text-navy-600 dark:text-teal-400" />
            Recent Audit Logs
          </h2>
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="text-xs uppercase text-slate-500 border-b border-slate-200 dark:border-slate-800">
                <tr>
                  <th className="py-2.5 pr-4">User</th>
                  <th className="py-2.5 pr-4">Action</th>
                  <th className="py-2.5">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {auditLogs.slice(0, 15).map((log) => (
                  <tr key={log.id}>
                    <td className="py-2.5 pr-4 font-medium">{log.user_name}</td>
                    <td className="py-2.5 pr-4 text-slate-600 dark:text-slate-300">{log.action}</td>
                    <td className="py-2.5 text-slate-500 text-xs">
                      {new Date(log.created_at).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
