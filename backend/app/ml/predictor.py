"""
AttriSense AI - Model Inference & Explanation Service
Loads the pre-trained Stacking Classifier from Joblib (never trains on request).
Computes attrition probability, risk category, and data-driven contributing factors.
"""

import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from app.ml.train import ALL_FEATURES, CATEGORICAL_FEATURES, NUMERICAL_FEATURES


def get_project_root() -> Path:
    return Path(__file__).resolve().parents[3]


class AttritionPredictor:
    def __init__(self, model_path: Path | None = None, metrics_path: Path | None = None):
        root = get_project_root()
        self.model_path = model_path or (root / "trained_models" / "stacking_model.joblib")
        self.metrics_path = metrics_path or (root / "trained_models" / "model_metrics.json")
        self._artifact: dict[str, Any] | None = None
        self._metrics: dict[str, Any] | None = None

    def load(self) -> None:
        if not self.model_path.exists():
            raise FileNotFoundError(
                f"Trained model not found at {self.model_path}. Run `python -m app.ml.train` first."
            )
        self._artifact = joblib.load(self.model_path)
        if self.metrics_path.exists():
            with open(self.metrics_path, "r", encoding="utf-8") as f:
                self._metrics = json.load(f)

    @property
    def artifact(self) -> dict[str, Any]:
        if self._artifact is None:
            self.load()
        return self._artifact  # type: ignore[return-value]

    @property
    def version(self) -> str:
        return str(self.artifact.get("version", "v1.0.0"))

    def get_metrics(self) -> dict[str, Any]:
        if self._metrics is None:
            self.load()
        return self._metrics or {}

    def _prepare_dataframe(self, records: list[dict[str, Any]]) -> pd.DataFrame:
        defaults = self.artifact["feature_defaults"]
        rows = []
        for rec in records:
            row = {}
            for col in ALL_FEATURES:
                snake = self._to_snake(col)
                val = rec.get(col)
                if val is None or (isinstance(val, float) and np.isnan(val)) or val == "":
                    val = rec.get(snake)
                if val is None or (isinstance(val, float) and np.isnan(val)) or val == "":
                    val = defaults[col]
                row[col] = val
            rows.append(row)
        df = pd.DataFrame(rows, columns=ALL_FEATURES)
        for col in NUMERICAL_FEATURES:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(defaults[col])
        for col in CATEGORICAL_FEATURES:
            df[col] = df[col].astype(str).replace({"nan": defaults[col], "None": defaults[col], "": defaults[col]})
        return df

    @staticmethod
    def _to_snake(name: str) -> str:
        mapping = {
            "Age": "age",
            "DistanceFromHome": "distance_from_home",
            "Education": "education",
            "EnvironmentSatisfaction": "environment_satisfaction",
            "JobInvolvement": "job_involvement",
            "JobLevel": "job_level",
            "JobSatisfaction": "job_satisfaction",
            "MonthlyIncome": "monthly_income",
            "NumCompaniesWorked": "num_companies_worked",
            "PercentSalaryHike": "percent_salary_hike",
            "PerformanceRating": "performance_rating",
            "RelationshipSatisfaction": "relationship_satisfaction",
            "StockOptionLevel": "stock_option_level",
            "TotalWorkingYears": "total_working_years",
            "TrainingTimesLastYear": "training_times_last_year",
            "WorkLifeBalance": "work_life_balance",
            "YearsAtCompany": "years_at_company",
            "YearsInCurrentRole": "years_in_current_role",
            "YearsSinceLastPromotion": "years_since_last_promotion",
            "YearsWithCurrManager": "years_with_curr_manager",
            "BusinessTravel": "business_travel",
            "Department": "department",
            "EducationField": "education_field",
            "Gender": "gender",
            "JobRole": "job_role",
            "MaritalStatus": "marital_status",
            "OverTime": "overtime",
        }
        return mapping.get(name, name.lower())

    @staticmethod
    def categorize_risk(probability: float, low_threshold: float = 0.35, high_threshold: float = 0.65) -> str:
        if probability >= high_threshold:
            return "High"
        if probability >= low_threshold:
            return "Medium"
        return "Low"

    def _explain_record(self, row_df: pd.DataFrame) -> list[dict[str, Any]]:
        pipeline = self.artifact["pipeline"]
        preprocessor = pipeline.named_steps["preprocessor"]
        lr_est = pipeline.named_steps["classifier"].named_estimators_["lr"]

        X_transformed = preprocessor.transform(row_df)
        feature_names = preprocessor.get_feature_names_out()
        coefs = lr_est.coef_[0]
        contributions = X_transformed[0] * coefs

        raw = row_df.iloc[0].to_dict()
        factors = []
        agg: dict[str, float] = {}
        for fname, contrib in zip(feature_names, contributions):
            clean = str(fname).replace("num__", "").replace("cat__", "")
            base_feat = clean.split("_")[0] if clean.split("_")[0] in CATEGORICAL_FEATURES else clean
            agg[base_feat] = agg.get(base_feat, 0.0) + float(contrib)

        sorted_feats = sorted(agg.items(), key=lambda x: x[1], reverse=True)
        for feat, score in sorted_feats:
            if score <= 0.05:
                continue
            label = self._humanize_factor(feat, raw.get(feat))
            if label:
                factors.append({"feature": feat, "label": label, "impact": round(score, 3)})
            if len(factors) >= 5:
                break

        if not factors:
            top_neg = sorted(agg.items(), key=lambda x: x[1])[:3]
            for feat, score in top_neg:
                label = self._humanize_protective_factor(feat, raw.get(feat))
                if label:
                    factors.append({"feature": feat, "label": label, "impact": round(score, 3)})

        return factors

    @staticmethod
    def _humanize_factor(feat: str, val: Any) -> str | None:
        if feat == "OverTime" and str(val) == "Yes":
            return "Frequent overtime workload"
        if feat == "JobSatisfaction" and float(val) <= 2:
            return f"Lower job satisfaction ({int(float(val))}/4)"
        if feat == "WorkLifeBalance" and float(val) <= 2:
            return f"Strained work-life balance ({int(float(val))}/4)"
        if feat == "EnvironmentSatisfaction" and float(val) <= 2:
            return f"Low work environment satisfaction ({int(float(val))}/4)"
        if feat == "YearsAtCompany" and float(val) <= 2:
            return f"Shorter company tenure ({int(float(val))} yrs)"
        if feat == "MonthlyIncome" and float(val) < 4000:
            return f"Lower monthly compensation (${int(float(val)):,})"
        if feat == "DistanceFromHome" and float(val) >= 15:
            return f"Long commute distance ({int(float(val))} miles)"
        if feat == "BusinessTravel" and str(val) == "Travel_Frequently":
            return "Frequent business travel"
        if feat == "MaritalStatus" and str(val) == "Single":
            return "Early-career mobility profile (Single)"
        if feat == "JobInvolvement" and float(val) <= 2:
            return f"Lower job involvement ({int(float(val))}/4)"
        if feat == "StockOptionLevel" and float(val) == 0:
            return "No equity / stock option incentives"
        if feat == "YearsSinceLastPromotion" and float(val) >= 4:
            return f"{int(float(val))} years since last promotion"
        if feat == "NumCompaniesWorked" and float(val) >= 4:
            return f"History of frequent job changes ({int(float(val))} companies)"
        return f"{feat} ({val})"

    @staticmethod
    def _humanize_protective_factor(feat: str, val: Any) -> str | None:
        if feat == "OverTime" and str(val) == "No":
            return "No overtime workload"
        if feat == "JobSatisfaction" and float(val) >= 3:
            return f"Strong job satisfaction ({int(float(val))}/4)"
        if feat == "WorkLifeBalance" and float(val) >= 3:
            return f"Healthy work-life balance ({int(float(val))}/4)"
        if feat == "YearsAtCompany" and float(val) >= 5:
            return f"Established company tenure ({int(float(val))} yrs)"
        if feat == "MonthlyIncome" and float(val) >= 6000:
            return f"Competitive compensation (${int(float(val)):,})"
        return f"Stable {feat} ({val})"

    @staticmethod
    def generate_hr_guidance(risk_category: str, factors: list[dict[str, Any]]) -> list[str]:
        guidance = []
        factor_keys = {f["feature"] for f in factors}
        if risk_category == "High":
            guidance.append("Schedule a supportive 1-on-1 stay interview to understand career goals and concerns.")
        elif risk_category == "Medium":
            guidance.append("Check in during the next regular 1-on-1 to proactively address engagement.")
        else:
            guidance.append("Maintain current engagement practices and recognize ongoing contributions.")

        if "OverTime" in factor_keys or "WorkLifeBalance" in factor_keys:
            guidance.append("Review workload distribution and consider flexible scheduling or overtime relief.")
        if "MonthlyIncome" in factor_keys or "StockOptionLevel" in factor_keys:
            guidance.append("Benchmark total compensation and benefits against current market bands.")
        if "YearsSinceLastPromotion" in factor_keys or "JobSatisfaction" in factor_keys:
            guidance.append("Discuss skill development, mentoring, and internal mobility opportunities.")
        return guidance

    def predict_one(
        self,
        record: dict[str, Any],
        low_threshold: float = 0.35,
        high_threshold: float = 0.65,
        decision_threshold: float = 0.50,
    ) -> dict[str, Any]:
        df = self._prepare_dataframe([record])
        pipeline = self.artifact["pipeline"]
        proba = float(pipeline.predict_proba(df)[0][1])
        predicted_class = "Leave" if proba >= decision_threshold else "Stay"
        risk_category = self.categorize_risk(proba, low_threshold, high_threshold)
        factors = self._explain_record(df)
        guidance = self.generate_hr_guidance(risk_category, factors)
        return {
            "predicted_class": predicted_class,
            "attrition_probability": round(proba, 4),
            "risk_category": risk_category,
            "contributing_factors": factors,
            "hr_guidance": guidance,
            "model_version": self.version,
        }

    def predict_batch(
        self,
        records: list[dict[str, Any]],
        low_threshold: float = 0.35,
        high_threshold: float = 0.65,
        decision_threshold: float = 0.50,
    ) -> list[dict[str, Any]]:
        if not records:
            return []
        df = self._prepare_dataframe(records)
        pipeline = self.artifact["pipeline"]
        probas = pipeline.predict_proba(df)[:, 1]
        results = []
        for i, proba in enumerate(probas):
            p = float(proba)
            predicted_class = "Leave" if p >= decision_threshold else "Stay"
            risk_category = self.categorize_risk(p, low_threshold, high_threshold)
            factors = self._explain_record(df.iloc[[i]])
            results.append(
                {
                    "predicted_class": predicted_class,
                    "attrition_probability": round(p, 4),
                    "risk_category": risk_category,
                    "contributing_factors": factors,
                    "model_version": self.version,
                }
            )
        return results


predictor = AttritionPredictor()
