import csv
import io
import math
from typing import Optional

import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy import asc, desc, or_
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.models.models import Employee, Prediction, User
from app.schemas.schemas import (
    EmployeeCreate,
    EmployeeListResponse,
    EmployeeResponse,
    EmployeeUpdate,
)
from app.services.audit_service import log_action
from database import get_db

router = APIRouter(prefix="/api/employees", tags=["Employees"])

CSV_COLUMNS = [
    "employee_code",
    "full_name",
    "age",
    "gender",
    "department",
    "job_role",
    "education",
    "education_field",
    "marital_status",
    "monthly_income",
    "job_level",
    "job_satisfaction",
    "environment_satisfaction",
    "relationship_satisfaction",
    "job_involvement",
    "work_life_balance",
    "years_at_company",
    "years_in_current_role",
    "years_since_last_promotion",
    "years_with_curr_manager",
    "total_working_years",
    "num_companies_worked",
    "training_times_last_year",
    "percent_salary_hike",
    "stock_option_level",
    "overtime",
    "business_travel",
    "distance_from_home",
    "performance_rating",
]


def _attach_latest_prediction(db: Session, emp: Employee) -> EmployeeResponse:
    latest = (
        db.query(Prediction)
        .filter(Prediction.employee_id == emp.id)
        .order_by(Prediction.created_at.desc())
        .first()
    )
    resp = EmployeeResponse.model_validate(emp)
    if latest:
        resp.latest_prediction = {
            "id": latest.id,
            "predicted_class": latest.predicted_class,
            "attrition_probability": latest.attrition_probability,
            "risk_category": latest.risk_category,
            "created_at": latest.created_at,
        }
    return resp


@router.get("/template-csv")
def download_template_csv(_: User = Depends(get_current_user)):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(CSV_COLUMNS)
    writer.writerow(
        [
            "EMP-2001",
            "Alex Morgan",
            32,
            "Female",
            "Research & Development",
            "Research Scientist",
            3,
            "Life Sciences",
            "Married",
            5800,
            2,
            3,
            3,
            3,
            3,
            3,
            4,
            2,
            1,
            2,
            7,
            2,
            3,
            14,
            1,
            "No",
            "Travel_Rarely",
            6,
            3,
        ]
    )
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=employee_import_template.csv"},
    )


@router.get("/export-csv")
def export_employees_csv(
    department: Optional[str] = None,
    job_role: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Employee)
    if department:
        query = query.filter(Employee.department == department)
    if job_role:
        query = query.filter(Employee.job_role == job_role)
    employees = query.order_by(Employee.id.asc()).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(CSV_COLUMNS)
    for e in employees:
        writer.writerow([getattr(e, col) for col in CSV_COLUMNS])
    output.seek(0)
    log_action(db, current_user.id, f"Exported {len(employees)} employee records to CSV")
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=employees_export.csv"},
    )


@router.post("/import-csv")
async def import_employees_csv(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please upload a valid .csv file.",
        )

    content = await file.read()
    try:
        df = pd.read_csv(io.BytesIO(content))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unable to parse CSV file: {exc}",
        )

    required_cols = {"employee_code", "age", "department", "job_role", "monthly_income"}
    rename_map = {
        "EmployeeNumber": "employee_code",
        "Age": "age",
        "Gender": "gender",
        "Department": "department",
        "JobRole": "job_role",
        "Education": "education",
        "EducationField": "education_field",
        "MaritalStatus": "marital_status",
        "MonthlyIncome": "monthly_income",
        "JobLevel": "job_level",
        "JobSatisfaction": "job_satisfaction",
        "EnvironmentSatisfaction": "environment_satisfaction",
        "RelationshipSatisfaction": "relationship_satisfaction",
        "JobInvolvement": "job_involvement",
        "WorkLifeBalance": "work_life_balance",
        "YearsAtCompany": "years_at_company",
        "YearsInCurrentRole": "years_in_current_role",
        "YearsSinceLastPromotion": "years_since_last_promotion",
        "YearsWithCurrManager": "years_with_curr_manager",
        "TotalWorkingYears": "total_working_years",
        "NumCompaniesWorked": "num_companies_worked",
        "TrainingTimesLastYear": "training_times_last_year",
        "PercentSalaryHike": "percent_salary_hike",
        "StockOptionLevel": "stock_option_level",
        "OverTime": "overtime",
        "BusinessTravel": "business_travel",
        "DistanceFromHome": "distance_from_home",
        "PerformanceRating": "performance_rating",
    }
    df = df.rename(columns=rename_map)

    missing = required_cols - set(df.columns)
    if missing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"CSV is missing required columns: {', '.join(sorted(missing))}",
        )

    created_count = 0
    errors = []
    for idx, row in df.iterrows():
        row_num = idx + 2
        try:
            code = str(row["employee_code"]).strip()
            if not code or code.lower() == "nan":
                raise ValueError("Missing employee_code")
            if db.query(Employee).filter(Employee.employee_code == code).first():
                raise ValueError(f"Duplicate employee_code '{code}'")

            emp = Employee(
                employee_code=code,
                full_name=str(row.get("full_name", f"Employee {code}")),
                age=int(row["age"]),
                gender=str(row.get("gender", "Male")),
                department=str(row["department"]).strip(),
                job_role=str(row["job_role"]).strip(),
                education=int(row.get("education", 3)),
                education_field=str(row.get("education_field", "Life Sciences")),
                marital_status=str(row.get("marital_status", "Married")),
                monthly_income=float(row["monthly_income"]),
                job_level=int(row.get("job_level", 2)),
                job_satisfaction=int(row.get("job_satisfaction", 3)),
                environment_satisfaction=int(row.get("environment_satisfaction", 3)),
                relationship_satisfaction=int(row.get("relationship_satisfaction", 3)),
                job_involvement=int(row.get("job_involvement", 3)),
                work_life_balance=int(row.get("work_life_balance", 3)),
                years_at_company=int(row.get("years_at_company", 3)),
                years_in_current_role=int(row.get("years_in_current_role", 2)),
                years_since_last_promotion=int(row.get("years_since_last_promotion", 1)),
                years_with_curr_manager=int(row.get("years_with_curr_manager", 2)),
                total_working_years=int(row.get("total_working_years", 6)),
                num_companies_worked=int(row.get("num_companies_worked", 1)),
                training_times_last_year=int(row.get("training_times_last_year", 2)),
                percent_salary_hike=int(row.get("percent_salary_hike", 13)),
                stock_option_level=int(row.get("stock_option_level", 1)),
                overtime=str(row.get("overtime", "No")),
                business_travel=str(row.get("business_travel", "Travel_Rarely")),
                distance_from_home=int(row.get("distance_from_home", 5)),
                performance_rating=int(row.get("performance_rating", 3)),
            )
            db.add(emp)
            db.commit()
            created_count += 1
        except Exception as exc:
            db.rollback()
            errors.append({"row": row_num, "error": str(exc)})

    log_action(db, current_user.id, f"Imported {created_count} employees via CSV ({len(errors)} skipped)")
    return {
        "created_count": created_count,
        "error_count": len(errors),
        "errors": errors[:25],
    }


@router.get("", response_model=EmployeeListResponse)
def list_employees(
    search: Optional[str] = None,
    department: Optional[str] = None,
    job_role: Optional[str] = None,
    sort_by: str = Query(default="id"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=100),
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Employee)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Employee.employee_code.ilike(pattern),
                Employee.full_name.ilike(pattern),
                Employee.department.ilike(pattern),
                Employee.job_role.ilike(pattern),
            )
        )
    if department:
        query = query.filter(Employee.department == department)
    if job_role:
        query = query.filter(Employee.job_role == job_role)

    allowed_sort = {
        "id": Employee.id,
        "employee_code": Employee.employee_code,
        "age": Employee.age,
        "monthly_income": Employee.monthly_income,
        "years_at_company": Employee.years_at_company,
        "department": Employee.department,
        "job_satisfaction": Employee.job_satisfaction,
    }
    sort_col = allowed_sort.get(sort_by, Employee.id)
    query = query.order_by(asc(sort_col) if sort_order == "asc" else desc(sort_col))

    total = query.count()
    total_pages = max(1, math.ceil(total / page_size))
    items = query.offset((page - 1) * page_size).limit(page_size).all()

    return EmployeeListResponse(
        items=[_attach_latest_prediction(db, e) for e in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post("", response_model=EmployeeResponse, status_code=status.HTTP_201_CREATED)
def create_employee(
    payload: EmployeeCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = db.query(Employee).filter(Employee.employee_code == payload.employee_code).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Employee code '{payload.employee_code}' already exists.",
        )

    emp = Employee(**payload.model_dump())
    db.add(emp)
    db.commit()
    db.refresh(emp)
    log_action(db, current_user.id, f"Created employee {emp.employee_code}")
    return _attach_latest_prediction(db, emp)


@router.get("/{employee_id}", response_model=EmployeeResponse)
def get_employee(
    employee_id: int,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found.")
    return _attach_latest_prediction(db, emp)


@router.put("/{employee_id}", response_model=EmployeeResponse)
def update_employee(
    employee_id: int,
    payload: EmployeeUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found.")

    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(emp, key, value)
    db.commit()
    db.refresh(emp)
    log_action(db, current_user.id, f"Updated employee {emp.employee_code}")
    return _attach_latest_prediction(db, emp)


@router.delete("/{employee_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_employee(
    employee_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found.")
    code = emp.employee_code
    db.delete(emp)
    db.commit()
    log_action(db, current_user.id, f"Deleted employee {code}")
