import { useEffect, useState } from "react";
import { Download, FileText } from "lucide-react";
import api from "../services/api";
import LoadingSpinner from "../components/LoadingSpinner";

export default function ReportsPage() {
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get("/api/reports/summary")
      .then((res) => setReport(res.data))
      .finally(() => setLoading(false));
  }, []);

  const downloadReport = async (format) => {
    const res = await api.get(`/api/reports/export?format=${format}`, { responseType: "blob" });
    const url = URL.createObjectURL(res.data);
    const a = document.createElement("a");
    a.href = url;
    a.download =
      format === "pdf" ? "attrisense_executive_report.pdf" : "attrisense_predictions_report.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  if (loading) return <LoadingSpinner label="Generating live report summary..." />;
  if (!report) return null;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
            Executive Reports & Analytics
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Export real database predictions and model performance summaries in CSV or PDF format.
          </p>
        </div>
        <div className="flex gap-2">
          <button onClick={() => downloadReport("csv")} className="btn-secondary">
            <Download className="w-4 h-4" />
            Download CSV
          </button>
          <button onClick={() => downloadReport("pdf")} className="btn-teal">
            <FileText className="w-4 h-4" />
            Download PDF Report
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="card-surface p-5">
          <div className="text-xs text-slate-500">Total Employees</div>
          <div className="text-2xl font-bold mt-1">{report.overview.total_employees}</div>
        </div>
        <div className="card-surface p-5">
          <div className="text-xs text-slate-500">Predicted Attrition Rate</div>
          <div className="text-2xl font-bold text-rose-600 mt-1">
            {report.overview.attrition_rate}%
          </div>
        </div>
        <div className="card-surface p-5">
          <div className="text-xs text-slate-500">Retention Rate</div>
          <div className="text-2xl font-bold text-teal-600 mt-1">
            {report.overview.retention_rate}%
          </div>
        </div>
        <div className="card-surface p-5">
          <div className="text-xs text-slate-500">High Risk Count</div>
          <div className="text-2xl font-bold text-amber-600 mt-1">
            {report.overview.risk_distribution.High}
          </div>
        </div>
      </div>

      <div className="card-surface p-6 space-y-4">
        <h2 className="text-lg font-semibold">Department-Wise Attrition Breakdown</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="text-xs uppercase text-slate-500 border-b border-slate-200 dark:border-slate-800">
              <tr>
                <th className="py-2.5 pr-4">Department</th>
                <th className="py-2.5 pr-4">Employees</th>
                <th className="py-2.5 pr-4">Predicted Stay</th>
                <th className="py-2.5 pr-4">Predicted Leave</th>
                <th className="py-2.5 pr-4">High Risk</th>
                <th className="py-2.5">Attrition Rate</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {report.departments.map((d) => (
                <tr key={d.department}>
                  <td className="py-3 pr-4 font-medium">{d.department}</td>
                  <td className="py-3 pr-4">{d.employee_count}</td>
                  <td className="py-3 pr-4 text-teal-600">{d.predicted_stay}</td>
                  <td className="py-3 pr-4 text-rose-600">{d.predicted_leave}</td>
                  <td className="py-3 pr-4">{d.high_risk}</td>
                  <td className="py-3 font-semibold">{d.attrition_rate}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
