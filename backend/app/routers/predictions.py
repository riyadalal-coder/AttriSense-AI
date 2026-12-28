import csv
import io
import json
import math
from typing import Optional

import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.ml.predictor import predictor
from app.models.models import Employee, Prediction, User
from app.schemas.schemas import (
    PredictionHistoryItem,
    PredictionHistoryListResponse,
    PredictionInput,
    PredictionResultResponse,
)
from app.services.audit_service import log_action
from app.services.settings_service import get_thresholds
from database import get_db

router = APIRouter(tags=["Predictions"])

REQUIRED_BULK_COLUMNS = {
    "age": ["age", "Age"],
    "department": ["department", "Department"],
    "job_role": ["job_role", "JobRole"],
    "monthly_income": ["monthly_income", "MonthlyIncome"],
}

BULK_TEMPLATE_COLUMNS = [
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


@router.get("/api/predict/bulk-template")
def download_bulk_template(_: User = Depends(get_current_user)):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(BULK_TEMPLATE_COLUMNS)
    writer.writerow(
        [
            "EMP-3001",
            "Jordan Lee",
            29,
            "Male",
            "Sales",
            "Sales Executive",
            3,
            "Marketing",
            "Single",
            3800,
            1,
            2,
            2,
            3,
            2,
            2,
            1,
            1,
            0,
            1,
            4,
            3,
            2,
            11,
            0,
            "Yes",
            "Travel_Frequently",
            18,
            3,
        ]
    )
    writer.writerow(
        [
            "EMP-3002",
            "Priya Nair",
            39,
            "Female",
            "Research & Development",
            "Research Director",
            4,
            "Life Sciences",
            "Married",
            14200,
            4,
            4,
            4,
            4,
            4,
            3,
            11,
            7,
            2,
            6,
            16,
            1,
            3,
            15,
            2,
            "No",
            "Travel_Rarely",
            4,
            3,
        ]
    )
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=bulk_prediction_template.csv"},
    )


@router.post("/api/predict", response_model=PredictionResultResponse)
def predict_single(
    payload: PredictionInput,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    thresholds = get_thresholds(db)
    record = payload.model_dump()
    result = predictor.predict_one(
        record,
        low_threshold=thresholds["low_risk_threshold"],
        high_threshold=thresholds["high_risk_threshold"],
        decision_threshold=thresholds["decision_threshold"],
    )

    emp_code = payload.employee_code
    emp_name = payload.full_name
    if payload.employee_id:
        emp = db.query(Employee).filter(Employee.id == payload.employee_id).first()
        if emp:
            emp_code = emp_code or emp.employee_code
            emp_name = emp_name or emp.full_name

    pred_row = Prediction(
        employee_id=payload.employee_id,
        employee_code_snapshot=emp_code or "ADHOC-CHECK",
        employee_name_snapshot=emp_name or "Individual Assessment",
        department_snapshot=payload.department,
        predicted_class=result["predicted_class"],
        attrition_probability=result["attrition_probability"],
        risk_category=result["risk_category"],
        contributing_factors_json=json.dumps(result["contributing_factors"]),
        model_version=result["model_version"],
        predicted_by=current_user.id,
    )
    db.add(pred_row)
    db.commit()
    db.refresh(pred_row)

    log_action(
        db,
        current_user.id,
        f"Ran individual prediction ({pred_row.employee_code_snapshot}: {pred_row.predicted_class}, {round(pred_row.attrition_probability*100)}%)",
    )

    return PredictionResultResponse(
        id=pred_row.id,
        employee_id=pred_row.employee_id,
        employee_code_snapshot=pred_row.employee_code_snapshot,
        employee_name_snapshot=pred_row.employee_name_snapshot,
        department_snapshot=pred_row.department_snapshot,
        predicted_class=result["predicted_class"],
        attrition_probability=result["attrition_probability"],
        risk_category=result["risk_category"],
        contributing_factors=result["contributing_factors"],
        hr_guidance=result["hr_guidance"],
        model_version=result["model_version"],
        created_at=pred_row.created_at,
    )


@router.post("/api/predict/bulk")
async def predict_bulk(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file format. Please upload a .csv file.",
        )

    content = await file.read()
    try:
        df = pd.read_csv(io.BytesIO(content))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unable to parse CSV file: {exc}",
        )

    if df.empty:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded CSV file is empty.",
        )

    missing_groups = []
    for canonical, aliases in REQUIRED_BULK_COLUMNS.items():
        if not any(a in df.columns for a in aliases):
            missing_groups.append(f"{canonical} (or {aliases[1]})")
    if missing_groups:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"CSV is missing required columns: {', '.join(missing_groups)}",
        )

    valid_records = []
    invalid_rows = []
    for idx, row in df.iterrows():
        row_num = idx + 2
        row_dict = row.to_dict()
        row_errors = []
        for canonical, aliases in REQUIRED_BULK_COLUMNS.items():
            val = None
            for a in aliases:
                if a in row_dict:
                    val = row_dict[a]
                    break
            if val is None or (isinstance(val, float) and pd.isna(val)) or str(val).strip() == "":
                row_errors.append(f"Missing {canonical}")
        if row_errors:
            invalid_rows.append({"row": row_num, "errors": row_errors})
        else:
            valid_records.append((row_num, row_dict))

    thresholds = get_thresholds(db)
    predictions = predictor.predict_batch(
        [r for _, r in valid_records],
        low_threshold=thresholds["low_risk_threshold"],
        high_threshold=thresholds["high_risk_threshold"],
        decision_threshold=thresholds["decision_threshold"],
    )

    results = []
    db_rows = []
    for (row_num, raw), pred in zip(valid_records, predictions):
        emp_code = str(
            raw.get("employee_code")
            or raw.get("EmployeeNumber")
            or f"BULK-ROW-{row_num}"
        )
        emp_name = str(raw.get("full_name") or f"Employee {emp_code}")
        dept = str(raw.get("department") or raw.get("Department") or "Unknown")
        role = str(raw.get("job_role") or raw.get("JobRole") or "Unknown")
        income = float(raw.get("monthly_income") or raw.get("MonthlyIncome") or 0)

        db_rows.append(
            Prediction(
                employee_id=None,
                employee_code_snapshot=emp_code,
                employee_name_snapshot=emp_name,
                department_snapshot=dept,
                predicted_class=pred["predicted_class"],
                attrition_probability=pred["attrition_probability"],
                risk_category=pred["risk_category"],
                contributing_factors_json=json.dumps(pred["contributing_factors"]),
                model_version=pred["model_version"],
                predicted_by=current_user.id,
            )
        )
        results.append(
            {
                "row": row_num,
                "employee_code": emp_code,
                "full_name": emp_name,
                "department": dept,
                "job_role": role,
                "monthly_income": income,
                "predicted_class": pred["predicted_class"],
                "attrition_probability": pred["attrition_probability"],
                "risk_category": pred["risk_category"],
                "contributing_factors": pred["contributing_factors"],
                "model_version": pred["model_version"],
            }
        )

    if db_rows:
        db.add_all(db_rows)
        db.commit()

    log_action(
        db,
        current_user.id,
        f"Bulk predicted {len(results)} records ({len(invalid_rows)} invalid rows flagged)",
    )

    return {
        "total_rows": int(len(df)),
        "valid_count": len(results),
        "invalid_count": len(invalid_rows),
        "invalid_rows": invalid_rows,
        "preview_columns": list(df.columns[:10]),
        "results": results,
    }


@router.get("/api/predictions", response_model=PredictionHistoryListResponse)
def list_predictions(
    search: Optional[str] = None,
    risk_category: Optional[str] = None,
    predicted_class: Optional[str] = None,
    department: Optional[str] = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=15, ge=1, le=100),
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Prediction)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Prediction.employee_code_snapshot.ilike(pattern),
                Prediction.employee_name_snapshot.ilike(pattern),
                Prediction.department_snapshot.ilike(pattern),
            )
        )
    if risk_category:
        query = query.filter(Prediction.risk_category == risk_category)
    if predicted_class:
        query = query.filter(Prediction.predicted_class == predicted_class)
    if department:
        query = query.filter(Prediction.department_snapshot == department)

    query = query.order_by(Prediction.created_at.desc())
    total = query.count()
    total_pages = max(1, math.ceil(total / page_size))
    rows = query.offset((page - 1) * page_size).limit(page_size).all()

    items = []
    for r in rows:
        factors = []
        if r.contributing_factors_json:
            try:
                factors = json.loads(r.contributing_factors_json)
            except Exception:
                factors = []
        items.append(
            PredictionHistoryItem(
                id=r.id,
                employee_id=r.employee_id,
                employee_code_snapshot=r.employee_code_snapshot,
                employee_name_snapshot=r.employee_name_snapshot,
                department_snapshot=r.department_snapshot,
                predicted_class=r.predicted_class,
                attrition_probability=r.attrition_probability,
                risk_category=r.risk_category,
                contributing_factors=factors,
                model_version=r.model_version,
                predicted_by=r.predicted_by,
                created_at=r.created_at,
            )
        )

    return PredictionHistoryListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/api/predictions/{prediction_id}", response_model=PredictionHistoryItem)
def get_prediction_detail(
    prediction_id: int,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    r = db.query(Prediction).filter(Prediction.id == prediction_id).first()
    if not r:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prediction not found.")
    factors = json.loads(r.contributing_factors_json) if r.contributing_factors_json else []
    return PredictionHistoryItem(
        id=r.id,
        employee_id=r.employee_id,
        employee_code_snapshot=r.employee_code_snapshot,
        employee_name_snapshot=r.employee_name_snapshot,
        department_snapshot=r.department_snapshot,
        predicted_class=r.predicted_class,
        attrition_probability=r.attrition_probability,
        risk_category=r.risk_category,
        contributing_factors=factors,
        model_version=r.model_version,
        predicted_by=r.predicted_by,
        created_at=r.created_at,
    )
