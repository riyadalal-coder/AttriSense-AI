import { useEffect, useState } from "react";
import { Bar, Line } from "react-chartjs-2";
import { HelpCircle, Layers } from "lucide-react";
import api from "../services/api";
import { CHART_COLORS } from "../charts/ChartSetup";
import LoadingSpinner from "../components/LoadingSpinner";

const METRIC_HELP = {
  Accuracy: "Percentage of all test employees whose attrition outcome was predicted correctly.",
  Precision: "When the model predicts an employee will leave, how often it is correct.",
  Recall: "Out of all employees who actually left, how many the model successfully identified.",
  "F1-Score": "Balanced harmonic mean of Precision and Recall.",
  "ROC-AUC": "Ability of the model to distinguish between employees who leave and stay across all thresholds.",
};

export default function ModelPerformancePage() {
  const [perf, setPerf] = useState(null);
  const [comparison, setComparison] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.get("/api/model/performance"), api.get("/api/model/comparison")])
      .then(([pRes, cRes]) => {
        setPerf(pRes.data);
        setComparison(cRes.data);
      })
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSpinner label="Loading model evaluation metrics..." />;
  if (!perf || !comparison) return null;

  const sm = perf.stacking_metrics;
  const cm = sm.confusion_matrix; // [[TN, FP], [FN, TP]]

  const comparisonBarData = {
    labels: comparison.models.map((m) => m.model_name),
    datasets: [
      {
        label: "Accuracy",
        data: comparison.models.map((m) => +(m.accuracy * 100).toFixed(2)),
        backgroundColor: CHART_COLORS.navy,
        borderRadius: 4,
      },
      {
        label: "F1-Score",
        data: comparison.models.map((m) => +(m.f1_score * 100).toFixed(2)),
        backgroundColor: CHART_COLORS.teal,
        borderRadius: 4,
      },
      {
        label: "ROC-AUC",
        data: comparison.models.map((m) => +(m.roc_auc * 100).toFixed(2)),
        backgroundColor: CHART_COLORS.indigo,
        borderRadius: 4,
      },
    ],
  };

  const palette = [
    CHART_COLORS.slate,
    CHART_COLORS.amber,
    CHART_COLORS.indigo,
    CHART_COLORS.navy,
    CHART_COLORS.teal,
  ];

  const rocLineData = {
    labels: comparison.models[0]?.roc_curve?.fpr || [],
    datasets: comparison.models.map((m, i) => ({
      label: `${m.model_name} (AUC ${m.roc_auc.toFixed(3)})`,
      data: m.roc_curve.fpr.map((x, idx) => ({ x, y: m.roc_curve.tpr[idx] })),
      borderColor: palette[i % palette.length],
      backgroundColor: "transparent",
      borderWidth: m.model_name === "Stacking Classifier" ? 3 : 1.8,
      pointRadius: 0,
      tension: 0.2,
    })),
  };

  const metricCards = [
    ["Accuracy", sm.accuracy],
    ["Precision", sm.precision],
    ["Recall", sm.recall],
    ["F1-Score", sm.f1_score],
    ["ROC-AUC", sm.roc_auc],
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
            Model Performance & Algorithm Comparison
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Actual evaluation results on the same unseen stratified test split ({perf.test_rows} records).
          </p>
        </div>
        <span className="inline-flex items-center gap-2 px-3 py-1.5 rounded-lg bg-navy-700 text-white text-xs font-medium">
          <Layers className="w-4 h-4 text-teal-400" />
          Active Model: {perf.model_name} ({perf.version})
        </span>
      </div>

      {/* Stacking Classifier Metric Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4">
        {metricCards.map(([label, val]) => (
          <div key={label} className="card-surface p-4">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-slate-500 uppercase">{label}</span>
              <span title={METRIC_HELP[label]} className="cursor-help text-slate-400">
                <HelpCircle className="w-3.5 h-3.5" />
              </span>
            </div>
            <div className="text-2xl font-bold text-slate-900 dark:text-white mt-2">
              {(val * 100).toFixed(2)}%
            </div>
          </div>
        ))}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card-surface p-5">
          <h2 className="text-sm font-semibold mb-4">Algorithm Comparison (%)</h2>
          <div className="h-72">
            <Bar
              data={comparisonBarData}
              options={{
                maintainAspectRatio: false,
                scales: { y: { beginAtZero: true, max: 100 } },
              }}
            />
          </div>
        </div>

        <div className="card-surface p-5">
          <h2 className="text-sm font-semibold mb-4">ROC Curve Comparison</h2>
          <div className="h-72">
            <Line
              data={rocLineData}
              options={{
                maintainAspectRatio: false,
                scales: {
                  x: { type: "linear", min: 0, max: 1, title: { display: true, text: "False Positive Rate" } },
                  y: { min: 0, max: 1, title: { display: true, text: "True Positive Rate" } },
                },
              }}
            />
          </div>
        </div>
      </div>

      {/* Confusion Matrix & Comparison Table */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="card-surface p-6 space-y-4">
          <h2 className="text-base font-semibold">Stacking Classifier Confusion Matrix</h2>
          <div className="grid grid-cols-2 gap-3 text-center">
            <div className="p-4 rounded-xl bg-teal-50 dark:bg-teal-900/30 border border-teal-200 dark:border-teal-800">
              <div className="text-xs text-slate-500">True Stay (TN)</div>
              <div className="text-2xl font-bold text-teal-700 dark:text-teal-300">{cm[0][0]}</div>
            </div>
            <div className="p-4 rounded-xl bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-800">
              <div className="text-xs text-slate-500">False Leave (FP)</div>
              <div className="text-2xl font-bold text-amber-700 dark:text-amber-300">{cm[0][1]}</div>
            </div>
            <div className="p-4 rounded-xl bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-800">
              <div className="text-xs text-slate-500">False Stay (FN)</div>
              <div className="text-2xl font-bold text-amber-700 dark:text-amber-300">{cm[1][0]}</div>
            </div>
            <div className="p-4 rounded-xl bg-navy-50 dark:bg-navy-800 border border-navy-200 dark:border-navy-700">
              <div className="text-xs text-slate-500">True Leave (TP)</div>
              <div className="text-2xl font-bold text-navy-700 dark:text-teal-300">{cm[1][1]}</div>
            </div>
          </div>
        </div>

        <div className="lg:col-span-2 card-surface p-6 space-y-4">
          <h2 className="text-base font-semibold">Full Model Comparison Table</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="text-xs uppercase text-slate-500 border-b border-slate-200 dark:border-slate-800">
                <tr>
                  <th className="py-2.5 pr-4">Model</th>
                  <th className="py-2.5 pr-4">Accuracy</th>
                  <th className="py-2.5 pr-4">Precision</th>
                  <th className="py-2.5 pr-4">Recall</th>
                  <th className="py-2.5 pr-4">F1-Score</th>
                  <th className="py-2.5">ROC-AUC</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {comparison.models.map((m) => (
                  <tr
                    key={m.model_name}
                    className={
                      m.model_name === "Stacking Classifier"
                        ? "bg-teal-50/50 dark:bg-teal-900/10 font-semibold"
                        : ""
                    }
                  >
                    <td className="py-2.5 pr-4">{m.model_name}</td>
                    <td className="py-2.5 pr-4">{(m.accuracy * 100).toFixed(2)}%</td>
                    <td className="py-2.5 pr-4">{(m.precision * 100).toFixed(2)}%</td>
                    <td className="py-2.5 pr-4">{(m.recall * 100).toFixed(2)}%</td>
                    <td className="py-2.5 pr-4">{(m.f1_score * 100).toFixed(2)}%</td>
                    <td className="py-2.5">{(m.roc_auc * 100).toFixed(2)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
