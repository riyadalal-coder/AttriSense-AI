import { useEffect, useState } from "react";
import { Bar, Doughnut, Line, Pie } from "react-chartjs-2";
import {
  AlertTriangle,
  ArrowUpRight,
  Lightbulb,
  ShieldCheck,
  TrendingDown,
  UserCheck,
  UserMinus,
  Users,
} from "lucide-react";
import { Link } from "react-router-dom";
import api from "../services/api";
import { CHART_COLORS } from "../charts/ChartSetup";
import LoadingSpinner from "../components/LoadingSpinner";

export default function DashboardPage() {
  const [summary, setSummary] = useState(null);
  const [departments, setDepartments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([api.get("/api/dashboard/summary"), api.get("/api/dashboard/department-analysis")])
      .then(([sumRes, deptRes]) => {
        setSummary(sumRes.data);
        setDepartments(deptRes.data);
      })
      .catch((err) => setError(err.response?.data?.detail || "Failed to load dashboard analytics."))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSpinner label="Loading HR workforce analytics..." />;
  if (error) {
    return (
      <div className="card-surface p-6 text-red-600 dark:text-red-400">
        {error}
      </div>
    );
  }

  const stayVsLeaveData = {
    labels: ["Predicted to Stay", "Predicted to Leave"],
    datasets: [
      {
        data: [summary.predicted_stay, summary.predicted_leave],
        backgroundColor: [CHART_COLORS.teal, CHART_COLORS.coral],
        borderWidth: 0,
      },
    ],
  };

  const deptDistData = {
    labels: departments.map((d) => d.department),
    datasets: [
      {
        data: departments.map((d) => d.employee_count),
        backgroundColor: [CHART_COLORS.navy, CHART_COLORS.teal, CHART_COLORS.indigo, CHART_COLORS.amber],
        borderWidth: 0,
      },
    ],
  };

  const deptAttritionData = {
    labels: departments.map((d) => d.department),
    datasets: [
      {
        label: "Predicted Stay",
        data: departments.map((d) => d.predicted_stay),
        backgroundColor: CHART_COLORS.teal,
        borderRadius: 6,
      },
      {
        label: "Predicted Leave",
        data: departments.map((d) => d.predicted_leave),
        backgroundColor: CHART_COLORS.coral,
        borderRadius: 6,
      },
    ],
  };

  const trendData = {
    labels: summary.monthly_trends.map((m) => m.month),
    datasets: [
      {
        label: "Attrition Rate (%)",
        data: summary.monthly_trends.map((m) => m.attrition_rate),
        borderColor: CHART_COLORS.teal,
        backgroundColor: "rgba(13, 148, 136, 0.14)",
        fill: true,
        tension: 0.35,
      },
    ],
  };

  const riskDistData = {
    labels: ["Low Risk", "Medium Risk", "High Risk"],
    datasets: [
      {
        label: "Employees",
        data: [
          summary.risk_distribution.Low || 0,
          summary.risk_distribution.Medium || 0,
          summary.risk_distribution.High || 0,
        ],
        backgroundColor: [CHART_COLORS.emerald, CHART_COLORS.amber, CHART_COLORS.coral],
        borderRadius: 6,
      },
    ],
  };

  const kpis = [
    {
      label: "Total Employees",
      value: summary.total_employees,
      sub: `${summary.total_assessed} assessed by model`,
      icon: Users,
      tone: "bg-navy-50 text-navy-700 dark:bg-navy-800 dark:text-teal-400",
    },
    {
      label: "Predicted to Stay",
      value: summary.predicted_stay,
      sub: `${summary.retention_rate}% retention rate`,
      icon: UserCheck,
      tone: "bg-teal-50 text-teal-700 dark:bg-teal-900/30 dark:text-teal-400",
    },
    {
      label: "Predicted to Leave",
      value: summary.predicted_leave,
      sub: `${summary.risk_distribution.High || 0} high-risk profiles`,
      icon: UserMinus,
      tone: "bg-rose-50 text-rose-700 dark:bg-rose-900/30 dark:text-rose-400",
    },
    {
      label: "Predicted Attrition Rate",
      value: `${summary.attrition_rate}%`,
      sub: "Live Stacking Classifier output",
      icon: TrendingDown,
      tone: "bg-amber-50 text-amber-700 dark:bg-amber-900/30 dark:text-amber-400",
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
            HR Workforce Retention Dashboard
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Real-time attrition risk insights computed from your database and Stacking Classifier predictions.
          </p>
        </div>
        <Link to="/predict" className="btn-teal">
          Run New Prediction
          <ArrowUpRight className="w-4 h-4" />
        </Link>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        {kpis.map((kpi) => {
          const Icon = kpi.icon;
          return (
            <div key={kpi.label} className="card-surface p-5 flex items-start justify-between">
              <div>
                <p className="text-xs font-medium uppercase tracking-wider text-slate-500 dark:text-slate-400">
                  {kpi.label}
                </p>
                <p className="text-3xl font-bold text-slate-900 dark:text-white mt-2">{kpi.value}</p>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">{kpi.sub}</p>
              </div>
              <div className={`p-3 rounded-xl ${kpi.tone}`}>
                <Icon className="w-5 h-5" />
              </div>
            </div>
          );
        })}
      </div>

      {/* Charts Row 1 */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="card-surface p-5">
          <h2 className="text-sm font-semibold mb-4">Predicted Stay vs. Leave</h2>
          <div className="h-60 flex items-center justify-center">
            <Pie data={stayVsLeaveData} options={{ maintainAspectRatio: false }} />
          </div>
        </div>

        <div className="card-surface p-5">
          <h2 className="text-sm font-semibold mb-4">Department Employee Distribution</h2>
          <div className="h-60 flex items-center justify-center">
            <Doughnut data={deptDistData} options={{ maintainAspectRatio: false }} />
          </div>
        </div>

        <div className="card-surface p-5">
          <h2 className="text-sm font-semibold mb-4">Risk Category Distribution</h2>
          <div className="h-60">
            <Bar
              data={riskDistData}
              options={{
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
              }}
            />
          </div>
        </div>
      </div>

      {/* Charts Row 2 */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card-surface p-5">
          <h2 className="text-sm font-semibold mb-4">Department-wise Predicted Attrition</h2>
          <div className="h-64">
            <Bar
              data={deptAttritionData}
              options={{
                maintainAspectRatio: false,
                scales: { x: { stacked: false }, y: { beginAtZero: true } },
              }}
            />
          </div>
        </div>

        <div className="card-surface p-5">
          <h2 className="text-sm font-semibold mb-4">Historical Prediction Attrition Trends</h2>
          <div className="h-64">
            <Line
              data={trendData}
              options={{
                maintainAspectRatio: false,
                scales: { y: { beginAtZero: true, max: 100 } },
              }}
            />
          </div>
        </div>
      </div>

      {/* AI-Based HR Recommendations */}
      <div className="card-surface p-6 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
          <div className="flex items-center gap-2">
            <Lightbulb className="w-5 h-5 text-teal-600" />
            <h2 className="text-lg font-semibold">AI-Supported HR Retention Recommendations</h2>
          </div>
          <span className="text-xs text-slate-500 dark:text-slate-400 flex items-center gap-1">
            <ShieldCheck className="w-3.5 h-3.5 text-teal-600" />
            Advisory suggestions for human HR review only
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {summary.recommendations.map((rec) => (
            <div
              key={rec.id}
              className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-800/40 space-y-2"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-medium text-teal-700 dark:text-teal-400">
                  {rec.category}
                </span>
                <span
                  className={`text-[11px] px-2 py-0.5 rounded-full font-medium ${
                    rec.priority === "High"
                      ? "bg-rose-100 text-rose-700 dark:bg-rose-900/40 dark:text-rose-300"
                      : "bg-slate-200 text-slate-700 dark:bg-slate-700 dark:text-slate-300"
                  }`}
                >
                  {rec.priority} Priority
                </span>
              </div>
              <h3 className="text-sm font-semibold text-slate-900 dark:text-white">{rec.title}</h3>
              <p className="text-xs font-medium text-navy-600 dark:text-teal-300">{rec.metric}</p>
              <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
                {rec.description}
              </p>
            </div>
          ))}
        </div>
      </div>

      {/* Recent Predictions */}
      <div className="card-surface p-6 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold">Recent Predictions</h2>
          <Link to="/history" className="text-sm text-teal-600 hover:text-teal-700 font-medium">
            View Full History →
          </Link>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="text-xs uppercase text-slate-500 border-b border-slate-200 dark:border-slate-800">
              <tr>
                <th className="py-2.5 pr-4">Employee</th>
                <th className="py-2.5 pr-4">Department</th>
                <th className="py-2.5 pr-4">Prediction</th>
                <th className="py-2.5 pr-4">Probability</th>
                <th className="py-2.5 pr-4">Risk</th>
                <th className="py-2.5">Date</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {summary.recent_predictions.map((p) => (
                <tr key={p.id}>
                  <td className="py-3 pr-4">
                    <div className="font-medium">{p.employee_name || p.employee_code}</div>
                    <div className="text-xs text-slate-500">{p.employee_code}</div>
                  </td>
                  <td className="py-3 pr-4 text-slate-600 dark:text-slate-300">{p.department}</td>
                  <td className="py-3 pr-4">
                    <span
                      className={`px-2.5 py-0.5 rounded-full text-xs font-medium ${
                        p.predicted_class === "Leave"
                          ? "bg-rose-100 text-rose-700 dark:bg-rose-900/40 dark:text-rose-300"
                          : "bg-teal-100 text-teal-700 dark:bg-teal-900/40 dark:text-teal-300"
                      }`}
                    >
                      {p.predicted_class}
                    </span>
                  </td>
                  <td className="py-3 pr-4 font-medium">
                    {Math.round(p.attrition_probability * 100)}%
                  </td>
                  <td className="py-3 pr-4">
                    <span
                      className={`inline-flex items-center gap-1 text-xs font-semibold ${
                        p.risk_category === "High"
                          ? "text-rose-600"
                          : p.risk_category === "Medium"
                          ? "text-amber-600"
                          : "text-emerald-600"
                      }`}
                    >
                      {p.risk_category === "High" && <AlertTriangle className="w-3.5 h-3.5" />}
                      {p.risk_category}
                    </span>
                  </td>
                  <td className="py-3 text-xs text-slate-500">
                    {new Date(p.created_at).toLocaleDateString()}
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
