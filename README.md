# AttriSense AI — Intelligent Employee Retention & Attrition Prediction System

AttriSense AI is a full-stack HR analytics SaaS application that predicts employee attrition risk using a **Scikit-learn Stacking Classifier** trained on the IBM HR Analytics Employee Attrition dataset (`dataset/employee_attrition.csv`).

> **Decision-Support Disclaimer:** Predictions and risk categories are statistical estimates intended solely to assist HR professionals with proactive retention strategies. They must never be used to automate hiring, firing, demotion, or disciplinary decisions.

---

## Architecture & Tech Stack

- **Frontend:** React 18, Vite, Tailwind CSS, React Router, Axios, Chart.js (`react-chartjs-2`), Lucide Icons
- **Backend:** Python 3.12, FastAPI, Pydantic, SQLAlchemy, JWT (`python-jose`), bcrypt (`passlib`), ReportLab (PDF reports)
- **Machine Learning:** Scikit-learn `StackingClassifier` (Logistic Regression, Decision Tree, Random Forest, Gradient Boosting + Logistic Regression meta-learner with 5-fold stratified CV), Pandas, NumPy, Joblib
- **Database:** SQLite (`attrisense.db` by default, SQLAlchemy ORM ready for PostgreSQL)

---

## Project Folder Structure

- `backend/app/main.py` — FastAPI application entry point, CORS, lifespan seeding, and router registration
- `backend/app/core/config.py` — Environment configuration (`pydantic-settings`)
- `backend/app/core/security.py` — Password hashing (`bcrypt`), JWT creation/verification, and RBAC dependencies (`Admin`, `HR Manager`)
- `backend/app/models/models.py` — SQLAlchemy ORM tables (`users`, `employees`, `predictions`, `model_versions`, `audit_logs`, `app_settings`)
- `backend/app/ml/train.py` — End-to-end leakage-free ML training & evaluation pipeline
- `backend/app/ml/predictor.py` — Pre-trained Joblib model loader, risk categorization, and per-employee factor explanation
- `backend/app/routers/` — Modular REST APIs (`auth.py`, `employees.py`, `predictions.py`, `dashboard.py`, `model_info.py`, `reports.py`)
- `frontend/src/pages/` — Dashboard, Employee Directory, Individual Prediction, Bulk Prediction, Model Performance, Prediction History, Reports, Profile & Settings
- `dataset/employee_attrition.csv` — IBM HR Analytics Employee Attrition dataset (1,470 rows, 35 columns)
- `trained_models/stacking_model.joblib` & `model_metrics.json` — Saved Stacking Classifier pipeline and test-split evaluation metrics
- `notebooks/model_training.ipynb` — Interactive training and ROC comparison notebook

---

## Windows 10/11 Setup & Run Instructions

### 1. Train the Machine Learning Model (Optional — already pre-trained in `trained_models/`)
```powershell
cd backend
.\.venv\Scripts\python.exe -m app.ml.train
```

### 2. Start the FastAPI Backend
```powershell
cd backend
.\.venv\Scripts\activate
uvicorn app.main:app --reload --port 8000
```
API docs will be available at `http://127.0.0.1:8000/docs`.

### 3. Start the React Frontend
Open a second terminal:
```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```
Open `http://localhost:5173` in your browser.

### Demo Accounts (Seeded Automatically on First Startup)
- **Admin:** `admin@attrisense.ai` / `Admin@123`
- **HR Manager:** `hr@attrisense.ai` / `HrManager@123`

---

## Running Tests

### Backend API & ML Tests
```powershell
cd backend
.\.venv\Scripts\pytest.exe -v
```

### Frontend Production Build Check
```powershell
cd frontend
npm.cmd run build
```

---

## Deployment Guide

1. **Environment:** Copy `.env.example` to `.env` and set a strong `SECRET_KEY`.
2. **Database:** Update `DATABASE_URL` in `.env` to a PostgreSQL connection string (e.g., `postgresql://user:pass@host:5432/attrisense`) and install `psycopg2-binary`.
3. **Backend:** Run `uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4` behind Nginx or a managed container service, ensuring `trained_models/stacking_model.joblib` and `trained_models/model_metrics.json` are deployed alongside the backend.
4. **Frontend:** Run `npm.cmd run build` and serve `frontend/dist/` via Nginx, Vercel, or Cloudflare Pages with `VITE_API_URL` pointing to your backend origin.
