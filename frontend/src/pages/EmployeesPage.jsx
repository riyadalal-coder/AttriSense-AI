import { useCallback, useEffect, useState } from "react";
import {
  Download,
  Edit3,
  Eye,
  FileDown,
  Plus,
  Search,
  Sparkles,
  Trash2,
  Upload,
  X,
} from "lucide-react";
import { useNavigate } from "react-router-dom";
import api from "../services/api";
import ConfirmDialog from "../components/ConfirmDialog";
import LoadingSpinner from "../components/LoadingSpinner";

const DEPARTMENTS = ["Research & Development", "Sales", "Human Resources"];
const JOB_ROLES = [
  "Sales Executive",
  "Research Scientist",
  "Laboratory Technician",
  "Manufacturing Director",
  "Healthcare Representative",
  "Manager",
  "Sales Representative",
  "Research Director",
  "Human Resources",
];

const EMPTY_FORM = {
  employee_code: "",
  full_name: "",
  age: 30,
  gender: "Male",
  department: "Research & Development",
  job_role: "Research Scientist",
  education: 3,
  education_field: "Life Sciences",
  marital_status: "Married",
  monthly_income: 5500,
  job_level: 2,
  job_satisfaction: 3,
  environment_satisfaction: 3,
  relationship_satisfaction: 3,
  job_involvement: 3,
  work_life_balance: 3,
  years_at_company: 3,
  years_in_current_role: 2,
  years_since_last_promotion: 1,
  years_with_curr_manager: 2,
  total_working_years: 6,
  num_companies_worked: 1,
  training_times_last_year: 2,
  percent_salary_hike: 13,
  stock_option_level: 1,
  overtime: "No",
  business_travel: "Travel_Rarely",
  distance_from_home: 5,
  performance_rating: 3,
};

export default function EmployeesPage() {
  const navigate = useNavigate();
  const [data, setData] = useState({ items: [], total: 0, page: 1, total_pages: 1 });
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [department, setDepartment] = useState("");
  const [jobRole, setJobRole] = useState("");
  const [sortBy, setSortBy] = useState("id");
  const [sortOrder, setSortOrder] = useState("desc");
  const [page, setPage] = useState(1);

  const [modalMode, setModalMode] = useState(null); // "add" | "edit" | "view"
  const [selectedEmp, setSelectedEmp] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);

  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);
  const [importMsg, setImportMsg] = useState("");

  const fetchEmployees = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get("/api/employees", {
        params: {
          search: search || undefined,
          department: department || undefined,
          job_role: jobRole || undefined,
          sort_by: sortBy,
          sort_order: sortOrder,
          page,
          page_size: 10,
        },
      });
      setData(res.data);
    } catch {
      setData({ items: [], total: 0, page: 1, total_pages: 1 });
    } finally {
      setLoading(false);
    }
  }, [search, department, jobRole, sortBy, sortOrder, page]);

  useEffect(() => {
    fetchEmployees();
  }, [fetchEmployees]);

  const openAdd = () => {
    setForm(EMPTY_FORM);
    setFormError("");
    setModalMode("add");
  };

  const openEdit = (emp) => {
    setSelectedEmp(emp);
    setForm({ ...EMPTY_FORM, ...emp });
    setFormError("");
    setModalMode("edit");
  };

  const openView = (emp) => {
    setSelectedEmp(emp);
    setModalMode("view");
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setFormError("");
    setSaving(true);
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
      if (modalMode === "add") {
        await api.post("/api/employees", payload);
      } else {
        await api.put(`/api/employees/${selectedEmp.id}`, payload);
      }
      setModalMode(null);
      fetchEmployees();
    } catch (err) {
      setFormError(err.response?.data?.detail || "Failed to save employee record.");
    } finally {
      setSaving(false);
    }
  };

  const confirmDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await api.delete(`/api/employees/${deleteTarget.id}`);
      setDeleteTarget(null);
      fetchEmployees();
    } finally {
      setDeleting(false);
    }
  };

  const handleImportCsv = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    setImportMsg("Importing CSV...");
    try {
      const res = await api.post("/api/employees/import-csv", fd, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setImportMsg(
        `Imported ${res.data.created_count} employees (${res.data.error_count} skipped).`
      );
      fetchEmployees();
    } catch (err) {
      setImportMsg(err.response?.data?.detail || "CSV import failed.");
    }
    e.target.value = "";
  };

  const downloadFile = async (url, filename) => {
    const res = await api.get(url, { responseType: "blob" });
    const blobUrl = URL.createObjectURL(res.data);
    const a = document.createElement("a");
    a.href = blobUrl;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(blobUrl);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Employee Directory</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Manage employee profiles, import/export CSV records, and trigger attrition assessments.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={() => downloadFile("/api/employees/template-csv", "employee_import_template.csv")}
            className="btn-secondary"
          >
            <FileDown className="w-4 h-4" />
            Template
          </button>
          <label className="btn-secondary cursor-pointer">
            <Upload className="w-4 h-4" />
            Import CSV
            <input type="file" accept=".csv" className="hidden" onChange={handleImportCsv} />
          </label>
          <button
            onClick={() => downloadFile("/api/employees/export-csv", "employees_export.csv")}
            className="btn-secondary"
          >
            <Download className="w-4 h-4" />
            Export CSV
          </button>
          <button onClick={openAdd} className="btn-teal">
            <Plus className="w-4 h-4" />
            Add Employee
          </button>
        </div>
      </div>

      {importMsg && (
        <div className="p-3 rounded-lg bg-teal-50 dark:bg-teal-900/20 border border-teal-200 dark:border-teal-800 text-sm text-teal-800 dark:text-teal-200 flex items-center justify-between">
          <span>{importMsg}</span>
          <button onClick={() => setImportMsg("")}>
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* Search & Filters */}
      <div className="card-surface p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
        <div className="relative lg:col-span-2">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
          <input
            type="text"
            placeholder="Search by code, name, or role..."
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
            className="input-field pl-9"
          />
        </div>
        <select
          value={department}
          onChange={(e) => {
            setDepartment(e.target.value);
            setPage(1);
          }}
          className="input-field"
        >
          <option value="">All Departments</option>
          {DEPARTMENTS.map((d) => (
            <option key={d} value={d}>
              {d}
            </option>
          ))}
        </select>
        <select
          value={jobRole}
          onChange={(e) => {
            setJobRole(e.target.value);
            setPage(1);
          }}
          className="input-field"
        >
          <option value="">All Job Roles</option>
          {JOB_ROLES.map((r) => (
            <option key={r} value={r}>
              {r}
            </option>
          ))}
        </select>
        <div className="flex gap-2">
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value)}
            className="input-field"
          >
            <option value="id">Newest</option>
            <option value="monthly_income">Monthly Income</option>
            <option value="years_at_company">Tenure</option>
            <option value="age">Age</option>
          </select>
          <select
            value={sortOrder}
            onChange={(e) => setSortOrder(e.target.value)}
            className="input-field w-24"
          >
            <option value="desc">Desc</option>
            <option value="asc">Asc</option>
          </select>
        </div>
      </div>

      {/* Table */}
      <div className="card-surface overflow-hidden">
        {loading ? (
          <LoadingSpinner />
        ) : data.items.length === 0 ? (
          <div className="p-12 text-center text-slate-500 dark:text-slate-400">
            No employee records match your current filters.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 dark:bg-slate-800/60 text-xs uppercase text-slate-500 border-b border-slate-200 dark:border-slate-800">
                <tr>
                  <th className="py-3 px-4">Employee</th>
                  <th className="py-3 px-4">Department & Role</th>
                  <th className="py-3 px-4">Income</th>
                  <th className="py-3 px-4">Tenure</th>
                  <th className="py-3 px-4">Overtime</th>
                  <th className="py-3 px-4">Latest Risk</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {data.items.map((emp) => (
                  <tr key={emp.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                    <td className="py-3 px-4">
                      <div className="font-medium text-slate-900 dark:text-white">
                        {emp.full_name || emp.employee_code}
                      </div>
                      <div className="text-xs text-slate-500">
                        {emp.employee_code} • Age {emp.age}
                      </div>
                    </td>
                    <td className="py-3 px-4">
                      <div>{emp.department}</div>
                      <div className="text-xs text-slate-500">{emp.job_role}</div>
                    </td>
                    <td className="py-3 px-4 font-medium">${emp.monthly_income.toLocaleString()}</td>
                    <td className="py-3 px-4">{emp.years_at_company} yrs</td>
                    <td className="py-3 px-4">
                      <span
                        className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                          emp.overtime === "Yes"
                            ? "bg-amber-100 text-amber-700 dark:bg-amber-900/30 dark:text-amber-300"
                            : "bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300"
                        }`}
                      >
                        {emp.overtime}
                      </span>
                    </td>
                    <td className="py-3 px-4">
                      {emp.latest_prediction ? (
                        <span
                          className={`px-2.5 py-0.5 rounded-full text-xs font-medium ${
                            emp.latest_prediction.risk_category === "High"
                              ? "bg-rose-100 text-rose-700 dark:bg-rose-900/40 dark:text-rose-300"
                              : emp.latest_prediction.risk_category === "Medium"
                              ? "bg-amber-100 text-amber-700 dark:bg-amber-900/40 dark:text-amber-300"
                              : "bg-emerald-100 text-emerald-700 dark:bg-emerald-900/40 dark:text-emerald-300"
                          }`}
                        >
                          {emp.latest_prediction.risk_category} (
                          {Math.round(emp.latest_prediction.attrition_probability * 100)}%)
                        </span>
                      ) : (
                        <span className="text-xs text-slate-400">Not assessed</span>
                      )}
                    </td>
                    <td className="py-3 px-4 text-right space-x-1">
                      <button
                        title="Predict Attrition"
                        onClick={() => navigate("/predict", { state: { employee: emp } })}
                        className="p-1.5 rounded-lg text-teal-600 hover:bg-teal-50 dark:hover:bg-teal-900/30"
                      >
                        <Sparkles className="w-4 h-4" />
                      </button>
                      <button
                        title="View Details"
                        onClick={() => openView(emp)}
                        className="p-1.5 rounded-lg text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800"
                      >
                        <Eye className="w-4 h-4" />
                      </button>
                      <button
                        title="Edit Employee"
                        onClick={() => openEdit(emp)}
                        className="p-1.5 rounded-lg text-navy-600 dark:text-blue-400 hover:bg-slate-100 dark:hover:bg-slate-800"
                      >
                        <Edit3 className="w-4 h-4" />
                      </button>
                      <button
                        title="Delete Employee"
                        onClick={() => setDeleteTarget(emp)}
                        className="p-1.5 rounded-lg text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-900/30"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination */}
        <div className="px-4 py-3 border-t border-slate-200 dark:border-slate-800 flex items-center justify-between text-sm">
          <span className="text-slate-500">
            Showing page {data.page} of {data.total_pages} ({data.total} employees)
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

      {/* Add / Edit / View Modal */}
      {modalMode && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 backdrop-blur-sm p-4 overflow-y-auto">
          <div className="card-surface max-w-3xl w-full p-6 space-y-4 my-8 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-bold">
                {modalMode === "add"
                  ? "Add New Employee"
                  : modalMode === "edit"
                  ? `Edit ${selectedEmp?.employee_code}`
                  : `Employee Details: ${selectedEmp?.employee_code}`}
              </h2>
              <button onClick={() => setModalMode(null)} className="p-1 text-slate-400 hover:text-slate-600">
                <X className="w-5 h-5" />
              </button>
            </div>

            {modalMode === "view" && selectedEmp ? (
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-4 text-sm">
                {[
                  ["Employee Code", selectedEmp.employee_code],
                  ["Full Name", selectedEmp.full_name || "—"],
                  ["Age / Gender", `${selectedEmp.age} / ${selectedEmp.gender}`],
                  ["Department", selectedEmp.department],
                  ["Job Role", selectedEmp.job_role],
                  ["Monthly Income", `$${selectedEmp.monthly_income.toLocaleString()}`],
                  ["Job Level", selectedEmp.job_level],
                  ["Job Satisfaction", `${selectedEmp.job_satisfaction} / 4`],
                  ["Work-Life Balance", `${selectedEmp.work_life_balance} / 4`],
                  ["Years at Company", `${selectedEmp.years_at_company} yrs`],
                  ["Years in Role", `${selectedEmp.years_in_current_role} yrs`],
                  ["Since Last Promotion", `${selectedEmp.years_since_last_promotion} yrs`],
                  ["Overtime", selectedEmp.overtime],
                  ["Business Travel", selectedEmp.business_travel],
                  ["Commute Distance", `${selectedEmp.distance_from_home} miles`],
                  ["Performance Rating", `${selectedEmp.performance_rating} / 4`],
                ].map(([k, v]) => (
                  <div key={k} className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60">
                    <div className="text-xs text-slate-500">{k}</div>
                    <div className="font-medium mt-0.5">{v}</div>
                  </div>
                ))}
              </div>
            ) : (
              <form onSubmit={handleSave} className="space-y-4">
                {formError && (
                  <div className="p-3 rounded-lg bg-red-50 text-red-700 text-sm">{formError}</div>
                )}
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                  <div>
                    <label className="block text-xs font-medium mb-1">Employee ID *</label>
                    <input
                      required
                      disabled={modalMode === "edit"}
                      value={form.employee_code}
                      onChange={(e) => setForm({ ...form, employee_code: e.target.value })}
                      placeholder="EMP-1050"
                      className="input-field"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium mb-1">Full Name</label>
                    <input
                      value={form.full_name || ""}
                      onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                      placeholder="Alex Morgan"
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
                    <label className="block text-xs font-medium mb-1">Gender</label>
                    <select
                      value={form.gender}
                      onChange={(e) => setForm({ ...form, gender: e.target.value })}
                      className="input-field"
                    >
                      <option value="Male">Male</option>
                      <option value="Female">Female</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-medium mb-1">Department *</label>
                    <select
                      value={form.department}
                      onChange={(e) => setForm({ ...form, department: e.target.value })}
                      className="input-field"
                    >
                      {DEPARTMENTS.map((d) => (
                        <option key={d} value={d}>{d}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-medium mb-1">Job Role *</label>
                    <select
                      value={form.job_role}
                      onChange={(e) => setForm({ ...form, job_role: e.target.value })}
                      className="input-field"
                    >
                      {JOB_ROLES.map((r) => (
                        <option key={r} value={r}>{r}</option>
                      ))}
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
                    <label className="block text-xs font-medium mb-1">Job Level (1-5)</label>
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
                    <label className="block text-xs font-medium mb-1">Education (1-5)</label>
                    <input
                      type="number"
                      min="1"
                      max="5"
                      value={form.education}
                      onChange={(e) => setForm({ ...form, education: e.target.value })}
                      className="input-field"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium mb-1">Job Satisfaction (1-4)</label>
                    <input
                      type="number"
                      min="1"
                      max="4"
                      value={form.job_satisfaction}
                      onChange={(e) => setForm({ ...form, job_satisfaction: e.target.value })}
                      className="input-field"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium mb-1">Work-Life Balance (1-4)</label>
                    <input
                      type="number"
                      min="1"
                      max="4"
                      value={form.work_life_balance}
                      onChange={(e) => setForm({ ...form, work_life_balance: e.target.value })}
                      className="input-field"
                    />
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
                    <label className="block text-xs font-medium mb-1">Distance From Home</label>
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
                    <label className="block text-xs font-medium mb-1">Performance Rating (1-4)</label>
                    <input
                      type="number"
                      min="1"
                      max="4"
                      value={form.performance_rating}
                      onChange={(e) => setForm({ ...form, performance_rating: e.target.value })}
                      className="input-field"
                    />
                  </div>
                </div>
                <div className="flex justify-end gap-2 pt-2">
                  <button type="button" onClick={() => setModalMode(null)} className="btn-secondary">
                    Cancel
                  </button>
                  <button type="submit" disabled={saving} className="btn-teal">
                    {saving ? "Saving..." : "Save Employee"}
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete Employee Record"
        message={`Are you sure you want to permanently remove ${deleteTarget?.employee_code}? This action cannot be undone.`}
        confirmLabel="Delete Employee"
        loading={deleting}
        onCancel={() => setDeleteTarget(null)}
        onConfirm={confirmDelete}
      />
    </div>
  );
}
