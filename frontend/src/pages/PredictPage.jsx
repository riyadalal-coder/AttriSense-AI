import { useState } from "react";
import { useLocation } from "react-router-dom";
import {
  AlertCircle,
  CheckCircle2,
  HelpCircle,
  Info,
  ShieldAlert,
  Sparkles,
} from "lucide-react";
import api from "../services/api";

const INITIAL_STATE = {
  employee_id: null,
  employee_code: "",
  full_name: "",
  age: 31,
  gender: "Male",
  department: "Sales",
  job_role: "Sales Executive",
  education: 3,
  education_field: "Marketing",
  marital_status: "Single",
  monthly_income: 4200,
  job_level: 2,
  job_satisfaction: 2,
  environment_satisfaction: 2,
  relationship_satisfaction: 3,
  job_involvement: 3,
  work_life_balance: 2,
  years_at_company: 2,
  years_in_current_role: 1,
  years_since_last_promotion: 1,
  years_with_curr_manager: 1,
  total_working_years: 5,
  num_companies_worked: 2,
  training_times_last_year: 2,
  percent_salary_hike: 12,
  stock_option_level: 0,
  overtime: "Yes",
  business_travel: "Travel_Frequently",
  distance_from_home: 14,
  performance_rating: 3,
};

export default function PredictPage() {
  const location = useLocation();
  const prefilled = location.state?.employee;

  const [form, setForm] = useState(() =>
    prefilled
      ? {
          ...INITIAL_STATE,
          ...prefilled,
          employee_id: prefilled.id,
        }
      : INITIAL_STATE
  );
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handlePredict = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const payload = {
        ...form,
        age: Number(form.age),
        education: Number(form.education),
        monthly_income: Number(form.monthly_income),
        job_level: Number(form.job_level),
        job_satisfaction: Number(form.job_satisfaction),
        environment_satisfaction: Number(form.environment_satisfaction),
        relationship_satisfaction: Number(form.relationship_satisfaction),
        job_involvement: Number(form.job_involvement),
        work_life_balance: Number(form.work_life_balance),
        years_at_company: Number(form.years_at_company),
        years_in_current_role: Number(form.years_in_current_role),
        years_since_last_promotion: Number(form.years_since_last_promotion),
        years_with_curr_manager: Number(form.years_with_curr_manager),
        total_working_years: Number(form.total_working_years),
        num_companies_worked: Number(form.num_companies_worked),
        training_times_last_year: Number(form.training_times_last_year),
        percent_salary_hike: Number(form.percent_salary_hike),
        stock_option_level: Number(form.stock_option_level),
        distance_from_home: Number(form.distance_from_home),
        performance_rating: Number(form.performance_rating),
      };
      const res = await api.post("/api/predict", payload);
      setResult(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Prediction request failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
          Individual Employee Attrition Prediction
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Enter employee profile details to compute attrition probability using the trained Stacking Classifier.
        </p>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <form onSubmit={handlePredict} className="xl:col-span-2 card-surface p-6 space-y-5">
          {error && (
            <div className="p-3 rounded-lg bg-red-50 text-red-700 text-sm flex items-center gap-2">
              <AlertCircle className="w-4 h-4" />
              {error}
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-medium mb-1">Employee ID (Optional)</label>
              <input
                value={form.employee_code || ""}
                onChange={(e) => setForm({ ...form, employee_code: e.target.value })}
                placeholder="EMP-1024"
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Employee Name (Optional)</label>
              <input
                value={form.full_name || ""}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                placeholder="Jordan Lee"
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Age *</label>
              <input
                type="number"
                min="18"
                max="80"
                required
                value={form.age}
                onChange={(e) => setForm({ ...form, age: e.target.value })}
                className="input-field"
              />
            </div>

            <div>
              <label className="block text-xs font-medium mb-1">Department</label>
              <select
                value={form.department}
                onChange={(e) => setForm({ ...form, department: e.target.value })}
                className="input-field"
              >
                <option value="Research & Development">Research & Development</option>
                <option value="Sales">Sales</option>
                <option value="Human Resources">Human Resources</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Job Role</label>
              <select
                value={form.job_role}
                onChange={(e) => setForm({ ...form, job_role: e.target.value })}
                className="input-field"
              >
                <option value="Sales Executive">Sales Executive</option>
                <option value="Research Scientist">Research Scientist</option>
                <option value="Laboratory Technician">Laboratory Technician</option>
                <option value="Manufacturing Director">Manufacturing Director</option>
                <option value="Healthcare Representative">Healthcare Representative</option>
                <option value="Manager">Manager</option>
                <option value="Sales Representative">Sales Representative</option>
                <option value="Research Director">Research Director</option>
                <option value="Human Resources">Human Resources</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Monthly Income ($) *</label>
              <input
                type="number"
                min="500"
                required
                value={form.monthly_income}
                onChange={(e) => setForm({ ...form, monthly_income: e.target.value })}
                className="input-field"
              />
            </div>

            <div>
              <label className="flex items-center gap-1 text-xs font-medium mb-1">
                Job Satisfaction (1–4)
                <span title="1 = Low, 2 = Medium, 3 = High, 4 = Very High">
                  <HelpCircle className="w-3.5 h-3.5 text-slate-400" />
                </span>
              </label>
              <select
                value={form.job_satisfaction}
                onChange={(e) => setForm({ ...form, job_satisfaction: e.target.value })}
                className="input-field"
              >
                <option value={1}>1 - Low</option>
                <option value={2}>2 - Medium</option>
                <option value={3}>3 - High</option>
                <option value={4}>4 - Very High</option>
              </select>
            </div>
            <div>
              <label className="flex items-center gap-1 text-xs font-medium mb-1">
                Work-Life Balance (1–4)
                <span title="1 = Bad, 2 = Good, 3 = Better, 4 = Best">
                  <HelpCircle className="w-3.5 h-3.5 text-slate-400" />
                </span>
              </label>
              <select
                value={form.work_life_balance}
                onChange={(e) => setForm({ ...form, work_life_balance: e.target.value })}
                className="input-field"
              >
                <option value={1}>1 - Strained</option>
                <option value={2}>2 - Fair</option>
                <option value={3}>3 - Good</option>
                <option value={4}>4 - Excellent</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Overtime</label>
              <select
                value={form.overtime}
                onChange={(e) => setForm({ ...form, overtime: e.target.value })}
                className="input-field"
              >
                <option value="No">No</option>
                <option value="Yes">Yes</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-medium mb-1">Years at Company</label>
              <input
                type="number"
                min="0"
                max="60"
                value={form.years_at_company}
                onChange={(e) => setForm({ ...form, years_at_company: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Years in Current Role</label>
              <input
                type="number"
                min="0"
                max="60"
                value={form.years_in_current_role}
                onChange={(e) => setForm({ ...form, years_in_current_role: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Years Since Last Promotion</label>
              <input
                type="number"
                min="0"
                max="60"
                value={form.years_since_last_promotion}
                onChange={(e) => setForm({ ...form, years_since_last_promotion: e.target.value })}
                className="input-field"
              />
            </div>

            <div>
              <label className="block text-xs font-medium mb-1">Business Travel</label>
              <select
                value={form.business_travel}
                onChange={(e) => setForm({ ...form, business_travel: e.target.value })}
                className="input-field"
              >
                <option value="Travel_Rarely">Travel Rarely</option>
                <option value="Travel_Frequently">Travel Frequently</option>
                <option value="Non-Travel">Non-Travel</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Distance From Home (miles)</label>
              <input
                type="number"
                min="0"
                max="200"
                value={form.distance_from_home}
                onChange={(e) => setForm({ ...form, distance_from_home: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Job Level (1–5)</label>
              <input
                type="number"
                min="1"
                max="5"
                value={form.job_level}
                onChange={(e) => setForm({ ...form, job_level: e.target.value })}
                className="input-field"
              />
            </div>

            <div>
              <label className="block text-xs font-medium mb-1">Marital Status</label>
              <select
                value={form.marital_status}
                onChange={(e) => setForm({ ...form, marital_status: e.target.value })}
                className="input-field"
              >
                <option value="Married">Married</option>
                <option value="Single">Single</option>
                <option value="Divorced">Divorced</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Stock Option Level (0–3)</label>
              <input
                type="number"
                min="0"
                max="3"
                value={form.stock_option_level}
                onChange={(e) => setForm({ ...form, stock_option_level: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Environment Satisfaction (1–4)</label>
              <input
                type="number"
                min="1"
                max="4"
                value={form.environment_satisfaction}
                onChange={(e) => setForm({ ...form, environment_satisfaction: e.target.value })}
                className="input-field"
              />
            </div>
          </div>

          <div className="pt-2">
            <button type="submit" disabled={loading} className="btn-teal w-full sm:w-auto">
              <Sparkles className="w-4 h-4" />
              {loading ? "Analyzing with Stacking Classifier..." : "Predict Attrition"}
            </button>
          </div>
        </form>

        {/* Prediction Result Card */}
        <div className="card-surface p-6 space-y-5 h-fit">
          <h2 className="text-lg font-semibold">Prediction Result</h2>

          {!result ? (
            <div className="py-12 text-center text-sm text-slate-500 dark:text-slate-400">
              Submit the employee form to view the Stacking Classifier prediction, risk level, and key
              contributing factors.
            </div>
          ) : (
            <div className="space-y-5">
              <div
                className={`p-4 rounded-xl border ${
                  result.predicted_class === "Leave"
                    ? "bg-rose-50 dark:bg-rose-900/20 border-rose-200 dark:border-rose-800"
                    : "bg-teal-50 dark:bg-teal-900/20 border-teal-200 dark:border-teal-800"
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium uppercase tracking-wider text-slate-600 dark:text-slate-300">
                    Predicted Outcome
                  </span>
                  {result.predicted_class === "Leave" ? (
                    <ShieldAlert className="w-5 h-5 text-rose-600" />
                  ) : (
                    <CheckCircle2 className="w-5 h-5 text-teal-600" />
                  )}
                </div>
                <div className="text-3xl font-bold mt-1">{result.predicted_class}</div>
                <div className="mt-3 flex items-center justify-between text-sm">
                  <span>Attrition Probability</span>
                  <span className="font-bold">
                    {Math.round(result.attrition_probability * 100)}%
                  </span>
                </div>
                <div className="w-full h-2.5 bg-white/80 dark:bg-slate-800 rounded-full mt-1.5 overflow-hidden">
                  <div
                    className={`h-full rounded-full ${
                      result.risk_category === "High"
                        ? "bg-rose-600"
                        : result.risk_category === "Medium"
                        ? "bg-amber-500"
                        : "bg-emerald-500"
                    }`}
                    style={{ width: `${Math.round(result.attrition_probability * 100)}%` }}
                  />
                </div>
                <div className="mt-3 flex items-center justify-between text-sm">
                  <span>Risk Category</span>
                  <span
                    className={`font-semibold px-2.5 py-0.5 rounded-full text-xs ${
                      result.risk_category === "High"
                        ? "bg-rose-600 text-white"
                        : result.risk_category === "Medium"
                        ? "bg-amber-500 text-white"
                        : "bg-emerald-600 text-white"
                    }`}
                  >
                    {result.risk_category} Risk
                  </span>
                </div>
              </div>

              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2">
                  Key Contributing Factors
                </h3>
                <ul className="space-y-1.5 text-sm">
                  {result.contributing_factors.map((f, idx) => (
                    <li
                      key={idx}
                      className="flex items-center justify-between px-3 py-2 rounded-lg bg-slate-50 dark:bg-slate-800/60"
                    >
                      <span>{f.label}</span>
                    </li>
                  ))}
                </ul>
              </div>

              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2">
                  Recommended HR Guidance
                </h3>
                <ul className="space-y-1.5 text-xs text-slate-600 dark:text-slate-300 list-disc pl-4">
                  {result.hr_guidance.map((g, idx) => (
                    <li key={idx}>{g}</li>
                  ))}
                </ul>
              </div>

              <div className="p-3 rounded-lg bg-slate-100 dark:bg-slate-800/80 text-[11px] text-slate-500 dark:text-slate-400 flex items-start gap-2">
                <Info className="w-4 h-4 shrink-0 mt-0.5 text-teal-600" />
                <span>
                  Risk categories are statistical estimates from model {result.model_version}, not
                  certainty. Use as HR decision support alongside human judgment.
                </span>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
