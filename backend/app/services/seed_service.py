import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
from sqlalchemy.orm import Session

from app.core.security import get_password_hash
from app.ml.predictor import predictor
from app.models.models import Employee, ModelVersion, Prediction, User


def seed_initial_data(db: Session) -> None:
    if db.query(User).count() == 0:
        admin = User(
            name="System Administrator",
            email="admin@attrisense.ai",
            password_hash=get_password_hash("Admin@123"),
            role="Admin",
        )
        hr_manager = User(
            name="Sarah Jenkins",
            email="hr@attrisense.ai",
            password_hash=get_password_hash("HrManager@123"),
            role="HR Manager",
        )
        db.add_all([admin, hr_manager])
        db.commit()

    if db.query(ModelVersion).count() == 0:
        try:
            metrics = predictor.get_metrics()
            sm = metrics.get("stacking_metrics", {})
            if sm:
                mv = ModelVersion(
                    model_name="Stacking Classifier",
                    version=metrics.get("version", "v1.0.0"),
                    accuracy=sm.get("accuracy", 0.0),
                    precision=sm.get("precision", 0.0),
                    recall=sm.get("recall", 0.0),
                    f1_score=sm.get("f1_score", 0.0),
                    roc_auc=sm.get("roc_auc", 0.0),
                )
                db.add(mv)
                db.commit()
        except Exception:
            pass

    if db.query(Employee).count() == 0:
        dataset_path = Path(__file__).resolve().parents[3] / "dataset" / "employee_attrition.csv"
        if dataset_path.exists():
            df = pd.read_csv(dataset_path).head(60)
            admin_user = db.query(User).filter(User.role == "Admin").first()
            admin_id = admin_user.id if admin_user else None

            employees_to_add = []
            records_for_ml = []
            for idx, row in df.iterrows():
                emp_code = f"EMP-{int(row.get('EmployeeNumber', idx + 1001)):04d}"
                emp = Employee(
                    employee_code=emp_code,
                    full_name=f"Employee {emp_code}",
                    age=int(row["Age"]),
                    gender=str(row["Gender"]),
                    department=str(row["Department"]),
                    job_role=str(row["JobRole"]),
                    education=int(row["Education"]),
                    education_field=str(row["EducationField"]),
                    marital_status=str(row["MaritalStatus"]),
                    monthly_income=float(row["MonthlyIncome"]),
                    job_level=int(row["JobLevel"]),
                    job_satisfaction=int(row["JobSatisfaction"]),
                    environment_satisfaction=int(row["EnvironmentSatisfaction"]),
                    relationship_satisfaction=int(row["RelationshipSatisfaction"]),
                    job_involvement=int(row["JobInvolvement"]),
                    work_life_balance=int(row["WorkLifeBalance"]),
                    years_at_company=int(row["YearsAtCompany"]),
                    years_in_current_role=int(row["YearsInCurrentRole"]),
                    years_since_last_promotion=int(row["YearsSinceLastPromotion"]),
                    years_with_curr_manager=int(row["YearsWithCurrManager"]),
                    total_working_years=int(row["TotalWorkingYears"]),
                    num_companies_worked=int(row["NumCompaniesWorked"]),
                    training_times_last_year=int(row["TrainingTimesLastYear"]),
                    percent_salary_hike=int(row["PercentSalaryHike"]),
                    stock_option_level=int(row["StockOptionLevel"]),
                    overtime=str(row["OverTime"]),
                    business_travel=str(row["BusinessTravel"]),
                    distance_from_home=int(row["DistanceFromHome"]),
                    performance_rating=int(row["PerformanceRating"]),
                    actual_attrition=str(row["Attrition"]),
                )
                employees_to_add.append(emp)
                records_for_ml.append(row.to_dict())

            db.add_all(employees_to_add)
            db.commit()
            for emp in employees_to_add:
                db.refresh(emp)

            try:
                preds = predictor.predict_batch(records_for_ml)
                now = datetime.now(timezone.utc)
                pred_rows = []
                for i, (emp, pred) in enumerate(zip(employees_to_add, preds)):
                    created_ts = now - timedelta(days=(len(employees_to_add) - i) * 3)
                    pred_rows.append(
                        Prediction(
                            employee_id=emp.id,
                            employee_code_snapshot=emp.employee_code,
                            employee_name_snapshot=emp.full_name,
                            department_snapshot=emp.department,
                            predicted_class=pred["predicted_class"],
                            attrition_probability=pred["attrition_probability"],
                            risk_category=pred["risk_category"],
                            contributing_factors_json=json.dumps(pred["contributing_factors"]),
                            model_version=pred["model_version"],
                            predicted_by=admin_id,
                            created_at=created_ts,
                        )
                    )
                db.add_all(pred_rows)
                db.commit()
            except Exception:
                pass
