import { useState } from "react";
import {
  AlertCircle,
  Download,
  FileDown,
  FileSpreadsheet,
  Filter,
  Upload,
} from "lucide-react";
import api from "../services/api";

export default function BulkPredictPage() {
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [response, setResponse] = useState(null);
  const [highRiskOnly, setHighRiskOnly] = useState(false);

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!file) return;
    setError("");
    setLoading(true);
    const fd = new FormData();
    fd.append("file", file);
    try {
      const res = await api.post("/api/predict/bulk", fd, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setResponse(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Bulk prediction failed.");
      setResponse(null);
    } finally {
      setLoading(false);
    }
  };

  const downloadTemplate = async () => {
    const res = await api.get("/api/predict/bulk-template", { responseType: "blob" });
    const url = URL.createObjectURL(res.data);
    const a = document.createElement("a");
    a.href = url;
    a.download = "bulk_prediction_template.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  const downloadResultsCsv = () => {
    if (!response?.results?.length) return;
    const headers = [
      "Row",
      "Employee Code",
      "Full Name",
      "Department",
      "Job Role",
      "Monthly Income",
      "Predicted Class",
      "Attrition Probability (%)",
      "Risk Category",
    ];
    const rows = filteredResults.map((r) => [
      r.row,
      r.employee_code,
      r.full_name,
      r.department,
      r.job_role,
      r.monthly_income,
      r.predicted_class,
      Math.round(r.attrition_probability * 100),
      r.risk_category,
    ]);
    const csvContent =
      [headers, ...rows].map((row) => row.map((v) => `"${v}"`).join(",")).join("\n");
    const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "bulk_prediction_results.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  const filteredResults = response
    ? highRiskOnly
      ? response.results.filter((r) => r.risk_category === "High")
      : response.results
    : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
            Bulk Employee Attrition Prediction
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Upload a CSV of employee records to validate columns, detect missing values, and score all valid rows.
          </p>
        </div>
        <button onClick={downloadTemplate} className="btn-secondary">
          <FileDown className="w-4 h-4" />
          Download CSV Template
        </button>
      </div>

      <form onSubmit={handleUpload} className="card-surface p-6 space-y-4">
        <div className="flex flex-col sm:flex-row items-center gap-4">
          <label className="flex-1 w-full border-2 border-dashed border-slate-300 dark:border-slate-700 rounded-xl p-6 text-center cursor-pointer hover:border-teal-500 transition">
            <FileSpreadsheet className="w-8 h-8 mx-auto text-teal-600 mb-2" />
            <p className="text-sm font-medium">
              {file ? file.name : "Click to select an employee CSV file"}
            </p>
            <p className="text-xs text-slate-500 mt-1">
              Supports standard template or IBM HR Analytics CSV columns
            </p>
            <input
              type="file"
              accept=".csv"
              className="hidden"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
            />
          </label>

          <button type="submit" disabled={!file || loading} className="btn-teal w-full sm:w-auto">
            <Upload className="w-4 h-4" />
            {loading ? "Processing Batch..." : "Run Bulk Prediction"}
          </button>
        </div>

        {error && (
          <div className="p-3 rounded-lg bg-red-50 dark:bg-red-900/20 text-red-700 dark:text-red-300 text-sm flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}
      </form>

      {response && (
        <div className="space-y-4">
          {/* Summary Strip */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="card-surface p-4">
              <div className="text-xs text-slate-500">Total Uploaded Rows</div>
              <div className="text-2xl font-bold mt-1">{response.total_rows}</div>
            </div>
            <div className="card-surface p-4">
              <div className="text-xs text-slate-500">Valid Predictions Generated</div>
              <div className="text-2xl font-bold text-teal-600 mt-1">{response.valid_count}</div>
            </div>
            <div className="card-surface p-4">
              <div className="text-xs text-slate-500">Invalid Rows Flagged</div>
              <div className="text-2xl font-bold text-amber-600 mt-1">{response.invalid_count}</div>
            </div>
          </div>

          {response.invalid_rows?.length > 0 && (
            <div className="card-surface p-4 border-amber-300 dark:border-amber-800 bg-amber-50/70 dark:bg-amber-900/10">
              <h3 className="text-sm font-semibold text-amber-800 dark:text-amber-300 mb-2">
                Rows Flagged for Missing Required Values (Not Silently Discarded)
              </h3>
              <ul className="text-xs space-y-1 text-amber-700 dark:text-amber-200">
                {response.invalid_rows.slice(0, 10).map((ir) => (
                  <li key={ir.row}>
                    Row {ir.row}: {ir.errors.join(", ")}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Results Table */}
          <div className="card-surface p-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h2 className="text-lg font-semibold">Prediction Results ({filteredResults.length})</h2>
              <div className="flex items-center gap-3">
                <button
                  type="button"
                  onClick={() => setHighRiskOnly((v) => !v)}
                  className={`btn-secondary ${
                    highRiskOnly ? "border-rose-500 text-rose-600 dark:text-rose-400" : ""
                  }`}
                >
                  <Filter className="w-4 h-4" />
                  {highRiskOnly ? "Showing High Risk Only" : "Filter High Risk"}
                </button>
                <button type="button" onClick={downloadResultsCsv} className="btn-primary">
                  <Download className="w-4 h-4" />
                  Download Results CSV
                </button>
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead className="text-xs uppercase text-slate-500 border-b border-slate-200 dark:border-slate-800">
                  <tr>
                    <th className="py-2.5 pr-4">Employee</th>
                    <th className="py-2.5 pr-4">Department</th>
                    <th className="py-2.5 pr-4">Role</th>
                    <th className="py-2.5 pr-4">Prediction</th>
                    <th className="py-2.5 pr-4">Probability</th>
                    <th className="py-2.5">Risk</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {filteredResults.map((r) => (
                    <tr key={r.row}>
                      <td className="py-2.5 pr-4">
                        <div className="font-medium">{r.full_name}</div>
                        <div className="text-xs text-slate-500">{r.employee_code}</div>
                      </td>
                      <td className="py-2.5 pr-4">{r.department}</td>
                      <td className="py-2.5 pr-4 text-slate-500">{r.job_role}</td>
                      <td className="py-2.5 pr-4">
                        <span
                          className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                            r.predicted_class === "Leave"
                              ? "bg-rose-100 text-rose-700 dark:bg-rose-900/40 dark:text-rose-300"
                              : "bg-teal-100 text-teal-700 dark:bg-teal-900/40 dark:text-teal-300"
                          }`}
                        >
                          {r.predicted_class}
                        </span>
                      </td>
                      <td className="py-2.5 pr-4 font-medium">
                        {Math.round(r.attrition_probability * 100)}%
                      </td>
                      <td className="py-2.5 font-semibold">{r.risk_category}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
