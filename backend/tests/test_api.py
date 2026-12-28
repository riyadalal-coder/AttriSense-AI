import io
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Ensure backend root is on sys.path and use a dedicated test SQLite DB
BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))
os.environ["DATABASE_URL"] = f"sqlite:///{(BACKEND_DIR / 'test_attrisense.db').as_posix()}"

from app.main import app  # noqa: E402
from database import Base, engine  # noqa: E402


@pytest.fixture(scope="module")
def client():
    test_db = BACKEND_DIR / "test_attrisense.db"
    if test_db.exists():
        test_db.unlink()
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    if test_db.exists():
        test_db.unlink()


def get_auth_headers(client: TestClient, email: str, password: str) -> dict:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health(client: TestClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_auth_flow_and_rbac(client: TestClient):
    # Register a new HR Manager
    reg = client.post(
        "/api/auth/register",
        json={
            "name": "Test HR",
            "email": "testhr@attrisense.ai",
            "password": "Password123",
            "role": "HR Manager",
        },
    )
    assert reg.status_code == 201
    hr_token = reg.json()["access_token"]
    hr_headers = {"Authorization": f"Bearer {hr_token}"}

    # Verify /me
    me = client.get("/api/auth/me", headers=hr_headers)
    assert me.status_code == 200
    assert me.json()["role"] == "HR Manager"

    # HR Manager cannot access admin-only audit logs
    forbidden = client.get("/api/auth/audit-logs", headers=hr_headers)
    assert forbidden.status_code == 403

    # Admin can access audit logs
    admin_headers = get_auth_headers(client, "admin@attrisense.ai", "Admin@123")
    logs = client.get("/api/auth/audit-logs", headers=admin_headers)
    assert logs.status_code == 200
    assert isinstance(logs.json(), list)

    # Invalid login returns 401
    bad = client.post("/api/auth/login", json={"email": "admin@attrisense.ai", "password": "wrong"})
    assert bad.status_code == 401


def test_employee_crud_and_csv(client: TestClient):
    headers = get_auth_headers(client, "admin@attrisense.ai", "Admin@123")

    # Create
    create_res = client.post(
        "/api/employees",
        headers=headers,
        json={
            "employee_code": "EMP-TEST-01",
            "full_name": "Test Employee",
            "age": 29,
            "gender": "Female",
            "department": "Sales",
            "job_role": "Sales Executive",
            "monthly_income": 4200,
            "job_satisfaction": 2,
            "work_life_balance": 2,
            "overtime": "Yes",
            "years_at_company": 2,
        },
    )
    assert create_res.status_code == 201, create_res.text
    emp_id = create_res.json()["id"]

    # List & Search
    list_res = client.get("/api/employees?search=EMP-TEST-01", headers=headers)
    assert list_res.status_code == 200
    assert list_res.json()["total"] == 1

    # Update
    upd_res = client.put(
        f"/api/employees/{emp_id}",
        headers=headers,
        json={"monthly_income": 4800, "job_satisfaction": 3},
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["monthly_income"] == 4800

    # Export CSV
    exp_res = client.get("/api/employees/export-csv", headers=headers)
    assert exp_res.status_code == 200
    assert "EMP-TEST-01" in exp_res.text

    # Delete
    del_res = client.delete(f"/api/employees/{emp_id}", headers=headers)
    assert del_res.status_code == 204


def test_individual_and_bulk_prediction(client: TestClient):
    headers = get_auth_headers(client, "admin@attrisense.ai", "Admin@123")

    # Individual prediction
    pred_res = client.post(
        "/api/predict",
        headers=headers,
        json={
            "employee_code": "EMP-PRED-1",
            "full_name": "Prediction Check",
            "age": 27,
            "department": "Sales",
            "job_role": "Sales Representative",
            "monthly_income": 2500,
            "job_satisfaction": 1,
            "work_life_balance": 1,
            "overtime": "Yes",
            "years_at_company": 1,
        },
    )
    assert pred_res.status_code == 200, pred_res.text
    body = pred_res.json()
    assert body["predicted_class"] in ("Stay", "Leave")
    assert 0.0 <= body["attrition_probability"] <= 1.0
    assert body["risk_category"] in ("Low", "Medium", "High")
    assert len(body["contributing_factors"]) > 0

    # Bulk prediction with 1 valid row and 1 invalid row (missing monthly_income)
    csv_data = (
        "employee_code,full_name,age,department,job_role,monthly_income,overtime\n"
        "BULK-1,Alice,34,Research & Development,Research Scientist,7200,No\n"
        "BULK-2,Bob,28,Sales,Sales Executive,,Yes\n"
    )
    bulk_res = client.post(
        "/api/predict/bulk",
        headers=headers,
        files={"file": ("batch.csv", io.BytesIO(csv_data.encode("utf-8")), "text/csv")},
    )
    assert bulk_res.status_code == 200, bulk_res.text
    bdata = bulk_res.json()
    assert bdata["valid_count"] == 1
    assert bdata["invalid_count"] == 1


def test_dashboard_model_and_reports(client: TestClient):
    headers = get_auth_headers(client, "admin@attrisense.ai", "Admin@123")

    dash = client.get("/api/dashboard/summary", headers=headers)
    assert dash.status_code == 200
    assert dash.json()["total_employees"] >= 60

    dept = client.get("/api/dashboard/department-analysis", headers=headers)
    assert dept.status_code == 200
    assert len(dept.json()) >= 1

    perf = client.get("/api/model/performance", headers=headers)
    assert perf.status_code == 200
    assert perf.json()["stacking_metrics"]["roc_auc"] > 0.5

    comp = client.get("/api/model/comparison", headers=headers)
    assert comp.status_code == 200
    assert len(comp.json()["models"]) == 5

    pdf_res = client.get("/api/reports/export?format=pdf", headers=headers)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
