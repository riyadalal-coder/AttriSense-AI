import { useCallback, useEffect, useState } from "react";
import { Search } from "lucide-react";
import api from "../services/api";
import LoadingSpinner from "../components/LoadingSpinner";

export default function HistoryPage() {
  const [data, setData] = useState({ items: [], total: 0, page: 1, total_pages: 1 });
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [riskCategory, setRiskCategory] = useState("");
  const [predictedClass, setPredictedClass] = useState("");
  const [page, setPage] = useState(1);

  const fetchHistory = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get("/api/predictions", {
        params: {
          search: search || undefined,
          risk_category: riskCategory || undefined,
          predicted_class: predictedClass || undefined,
          page,
          page_size: 12,
        },
      });
      setData(res.data);
    } finally {
      setLoading(false);
    }
  }, [search, riskCategory, predictedClass, page]);

  useEffect(() => {
    fetchHistory();
  }, [fetchHistory]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Prediction History</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Audit and filter past individual and bulk attrition predictions stored in the database.
        </p>
      </div>

      <div className="card-surface p-4 grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div className="relative">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
          <input
            type="text"
            placeholder="Search employee ID, name, or department..."
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
            className="input-field pl-9"
          />
        </div>
        <select
          value={riskCategory}
          onChange={(e) => {
            setRiskCategory(e.target.value);
            setPage(1);
          }}
          className="input-field"
        >
          <option value="">All Risk Categories</option>
          <option value="High">High Risk</option>
          <option value="Medium">Medium Risk</option>
          <option value="Low">Low Risk</option>
        </select>
        <select
          value={predictedClass}
          onChange={(e) => {
            setPredictedClass(e.target.value);
            setPage(1);
          }}
          className="input-field"
        >
          <option value="">All Predictions</option>
          <option value="Leave">Leave</option>
          <option value="Stay">Stay</option>
        </select>
      </div>

      <div className="card-surface overflow-hidden">
        {loading ? (
          <LoadingSpinner />
        ) : data.items.length === 0 ? (
          <div className="p-12 text-center text-slate-500">No prediction records found.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 dark:bg-slate-800/60 text-xs uppercase text-slate-500 border-b border-slate-200 dark:border-slate-800">
                <tr>
                  <th className="py-3 px-4">Employee ID</th>
                  <th className="py-3 px-4">Employee Name</th>
                  <th className="py-3 px-4">Department</th>
                  <th className="py-3 px-4">Prediction</th>
                  <th className="py-3 px-4">Probability</th>
                  <th className="py-3 px-4">Risk</th>
                  <th className="py-3 px-4">Model</th>
                  <th className="py-3 px-4">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {data.items.map((item) => (
                  <tr key={item.id}>
                    <td className="py-3 px-4 font-medium">{item.employee_code_snapshot}</td>
                    <td className="py-3 px-4">{item.employee_name_snapshot || "—"}</td>
                    <td className="py-3 px-4 text-slate-500">{item.department_snapshot || "—"}</td>
                    <td className="py-3 px-4">
                      <span
                        className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                          item.predicted_class === "Leave"
                            ? "bg-rose-100 text-rose-700 dark:bg-rose-900/40 dark:text-rose-300"
                            : "bg-teal-100 text-teal-700 dark:bg-teal-900/40 dark:text-teal-300"
                        }`}
                      >
                        {item.predicted_class}
                      </span>
                    </td>
                    <td className="py-3 px-4 font-medium">
                      {Math.round(item.attrition_probability * 100)}%
                    </td>
                    <td className="py-3 px-4 font-semibold">{item.risk_category}</td>
                    <td className="py-3 px-4 text-xs text-slate-500">{item.model_version}</td>
                    <td className="py-3 px-4 text-xs text-slate-500">
                      {new Date(item.created_at).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <div className="px-4 py-3 border-t border-slate-200 dark:border-slate-800 flex items-center justify-between text-sm">
          <span className="text-slate-500">
            Page {data.page} of {data.total_pages} ({data.total} total)
          </span>
          <div className="flex gap-2">
            <button
              disabled={page <= 1}
              onClick={() => setPage((p) => p - 1)}
              className="btn-secondary py-1.5 px-3 disabled:opacity-40"
            >
              Previous
            </button>
            <button
              disabled={page >= data.total_pages}
              onClick={() => setPage((p) => p + 1)}
              className="btn-secondary py-1.5 px-3 disabled:opacity-40"
            >
              Next
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
