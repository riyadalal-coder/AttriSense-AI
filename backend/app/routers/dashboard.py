from collections import defaultdict
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.models.models import Employee, Prediction, User
from database import get_db

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


def _build_hr_recommendations(db: Session) -> list[dict]:
    """
    Generate HR retention strategy suggestions based on actual aggregated patterns
    across employees and high/medium-risk predictions. Never suggests punitive actions.
    """
    high_risk_preds = (
        db.query(Prediction).filter(Prediction.risk_category == "High").all()
    )
    employees = db.query(Employee).all()
    total_emp = len(employees)
    if total_emp == 0:
        return []

    recommendations = []

    overtime_count = sum(1 for e in employees if e.overtime == "Yes")
    if overtime_count / total_emp >= 0.2:
        recommendations.append(
            {
                "id": "workload-overtime",
                "title": "Review Employee Workload & Overtime",
                "category": "Workload & Wellbeing",
                "priority": "High" if overtime_count / total_emp >= 0.28 else "Medium",
                "metric": f"{round((overtime_count / total_emp) * 100)}% of tracked staff work overtime",
                "description": "Consider redistributing peak project workloads, hiring support capacity, or introducing flexible recovery days for teams with sustained overtime.",
            }
        )

    low_wlb = sum(1 for e in employees if e.work_life_balance <= 2)
    if low_wlb > 0:
        recommendations.append(
            {
                "id": "work-life-balance",
                "title": "Strengthen Work-Life Balance Programs",
                "category": "Culture & Flexibility",
                "priority": "High" if low_wlb / total_emp >= 0.25 else "Medium",
                "metric": f"{low_wlb} employees report strained work-life balance (score 1-2)",
                "description": "Explore hybrid scheduling, predictable core hours, and manager check-ins focused on sustainable pacing.",
            }
        )

    low_sat = sum(1 for e in employees if e.job_satisfaction <= 2)
    if low_sat > 0:
        recommendations.append(
            {
                "id": "satisfaction-surveys",
                "title": "Conduct Targeted Satisfaction & Stay Interviews",
                "category": "Engagement",
                "priority": "High" if low_sat / total_emp >= 0.30 else "Medium",
                "metric": f"{low_sat} employees show lower job satisfaction (score 1-2)",
                "description": "Run confidential pulse surveys and supportive stay interviews to uncover role blockers and recognition gaps.",
            }
        )

    stalled_promo = sum(1 for e in employees if e.years_since_last_promotion >= 4)
    if stalled_promo > 0:
        recommendations.append(
            {
                "id": "career-growth",
                "title": "Review Career Growth & Mobility Pathways",
                "category": "Career Development",
                "priority": "Medium",
                "metric": f"{stalled_promo} employees have 4+ years since last promotion",
                "description": "Establish transparent skill-progression frameworks, internal mobility tracks, and mentorship pairings.",
            }
        )

    if len(high_risk_preds) > 0:
        recommendations.append(
            {
                "id": "compensation-review",
                "title": "Evaluate Compensation & Recognition Bands",
                "category": "Total Rewards",
                "priority": "Medium",
                "metric": f"{len(high_risk_preds)} high-risk predictions flagged for HR review",
                "description": "Benchmark pay bands and non-monetary recognition programs for roles showing elevated attrition risk.",
            }
        )

    recommendations.append(
        {
            "id": "feedback-sessions",
            "title": "Organize Structured Feedback Sessions",
            "category": "Leadership & Communication",
            "priority": "Standard",
            "metric": "Ongoing retention best practice",
            "description": "Facilitate regular two-way feedback sessions between managers and teams. All model insights are advisory for human HR review only.",
        }
    )
    return recommendations[:6]


@router.get("/summary")
def get_dashboard_summary(
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    total_employees = db.query(Employee).count()

    # Latest prediction per employee + standalone predictions
    all_preds = db.query(Prediction).order_by(Prediction.created_at.desc()).all()

    # Deduplicate by employee_id where present so employee-level counts are accurate
    latest_by_emp: dict[int, Prediction] = {}
    standalone_preds: list[Prediction] = []
    for p in all_preds:
        if p.employee_id is not None:
            if p.employee_id not in latest_by_emp:
                latest_by_emp[p.employee_id] = p
        else:
            standalone_preds.append(p)

    active_preds = list(latest_by_emp.values()) if latest_by_emp else all_preds
    if not active_preds and standalone_preds:
        active_preds = standalone_preds

    predicted_leave = sum(1 for p in active_preds if p.predicted_class == "Leave")
    predicted_stay = sum(1 for p in active_preds if p.predicted_class == "Stay")
    total_assessed = len(active_preds)

    attrition_rate = round((predicted_leave / total_assessed) * 100, 1) if total_assessed else 0.0
    retention_rate = round((predicted_stay / total_assessed) * 100, 1) if total_assessed else 0.0

    risk_distribution = {
        "Low": sum(1 for p in active_preds if p.risk_category == "Low"),
        "Medium": sum(1 for p in active_preds if p.risk_category == "Medium"),
        "High": sum(1 for p in active_preds if p.risk_category == "High"),
    }

    # Monthly attrition trends from prediction timestamps in DB
    monthly_buckets: dict[str, dict[str, int]] = defaultdict(lambda: {"total": 0, "leave": 0, "stay": 0})
    for p in all_preds:
        month_key = p.created_at.strftime("%Y-%m")
        monthly_buckets[month_key]["total"] += 1
        if p.predicted_class == "Leave":
            monthly_buckets[month_key]["leave"] += 1
        else:
            monthly_buckets[month_key]["stay"] += 1

    monthly_trends = [
        {
            "month": m,
            "total": vals["total"],
            "leave": vals["leave"],
            "stay": vals["stay"],
            "attrition_rate": round((vals["leave"] / vals["total"]) * 100, 1) if vals["total"] else 0.0,
        }
        for m, vals in sorted(monthly_buckets.items())
    ]

    recent_predictions = [
        {
            "id": p.id,
            "employee_code": p.employee_code_snapshot,
            "employee_name": p.employee_name_snapshot,
            "department": p.department_snapshot,
            "predicted_class": p.predicted_class,
            "attrition_probability": p.attrition_probability,
            "risk_category": p.risk_category,
            "model_version": p.model_version,
            "created_at": p.created_at,
        }
        for p in all_preds[:8]
    ]

    return {
        "total_employees": total_employees,
        "total_assessed": total_assessed,
        "predicted_leave": predicted_leave,
        "predicted_stay": predicted_stay,
        "attrition_rate": attrition_rate,
        "retention_rate": retention_rate,
        "risk_distribution": risk_distribution,
        "monthly_trends": monthly_trends,
        "recent_predictions": recent_predictions,
        "recommendations": _build_hr_recommendations(db),
    }


@router.get("/department-analysis")
def get_department_analysis(
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    employees = db.query(Employee).all()
    all_preds = db.query(Prediction).order_by(Prediction.created_at.desc()).all()

    latest_by_emp: dict[int, Prediction] = {}
    for p in all_preds:
        if p.employee_id is not None and p.employee_id not in latest_by_emp:
            latest_by_emp[p.employee_id] = p

    dept_stats: dict[str, dict] = defaultdict(
        lambda: {
            "department": "",
            "employee_count": 0,
            "predicted_leave": 0,
            "predicted_stay": 0,
            "high_risk": 0,
            "avg_income": 0.0,
            "_income_sum": 0.0,
        }
    )

    for emp in employees:
        d = dept_stats[emp.department]
        d["department"] = emp.department
        d["employee_count"] += 1
        d["_income_sum"] += emp.monthly_income
        pred = latest_by_emp.get(emp.id)
        if pred:
            if pred.predicted_class == "Leave":
                d["predicted_leave"] += 1
            else:
                d["predicted_stay"] += 1
            if pred.risk_category == "High":
                d["high_risk"] += 1

    result = []
    for dept, d in sorted(dept_stats.items()):
        assessed = d["predicted_leave"] + d["predicted_stay"]
        result.append(
            {
                "department": dept,
                "employee_count": d["employee_count"],
                "predicted_leave": d["predicted_leave"],
                "predicted_stay": d["predicted_stay"],
                "high_risk": d["high_risk"],
                "attrition_rate": round((d["predicted_leave"] / assessed) * 100, 1) if assessed else 0.0,
                "avg_income": round(d["_income_sum"] / d["employee_count"], 2) if d["employee_count"] else 0.0,
            }
        )
    return result
