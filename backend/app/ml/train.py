"""
AttriSense AI - Machine Learning Training Pipeline
Trains 4 base classifiers and a Stacking Classifier on the IBM HR Analytics Employee Attrition dataset.
Prevents data leakage by fitting all preprocessing inside a Scikit-learn Pipeline on training data only.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier, StackingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

RANDOM_STATE = 42
MODEL_VERSION = "v1.0.0"

NUMERICAL_FEATURES = [
    "Age",
    "DistanceFromHome",
    "Education",
    "EnvironmentSatisfaction",
    "JobInvolvement",
    "JobLevel",
    "JobSatisfaction",
    "MonthlyIncome",
    "NumCompaniesWorked",
    "PercentSalaryHike",
    "PerformanceRating",
    "RelationshipSatisfaction",
    "StockOptionLevel",
    "TotalWorkingYears",
    "TrainingTimesLastYear",
    "WorkLifeBalance",
    "YearsAtCompany",
    "YearsInCurrentRole",
    "YearsSinceLastPromotion",
    "YearsWithCurrManager",
]

CATEGORICAL_FEATURES = [
    "BusinessTravel",
    "Department",
    "EducationField",
    "Gender",
    "JobRole",
    "MaritalStatus",
    "OverTime",
]

ALL_FEATURES = NUMERICAL_FEATURES + CATEGORICAL_FEATURES
TARGET_COL = "Attrition"


def get_project_root() -> Path:
    return Path(__file__).resolve().parents[3]


def build_preprocessor() -> ColumnTransformer:
    numeric_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("num", numeric_transformer, NUMERICAL_FEATURES),
            ("cat", categorical_transformer, CATEGORICAL_FEATURES),
        ]
    )


def evaluate_model(name: str, model: Pipeline, X_test: pd.DataFrame, y_test: pd.Series) -> dict:
    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]

    fpr, tpr, _ = roc_curve(y_test, y_proba)
    if len(fpr) > 60:
        idx = np.linspace(0, len(fpr) - 1, 60, dtype=int)
        fpr = fpr[idx]
        tpr = tpr[idx]

    cm = confusion_matrix(y_test, y_pred).tolist()
    report = classification_report(y_test, y_pred, target_names=["Stay", "Leave"], output_dict=True)

    return {
        "model_name": name,
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, y_proba)), 4),
        "confusion_matrix": cm,
        "roc_curve": {
            "fpr": [round(float(x), 4) for x in fpr],
            "tpr": [round(float(x), 4) for x in tpr],
        },
        "classification_report": report,
    }


def train_and_save(dataset_path: Path | None = None, output_dir: Path | None = None) -> dict:
    root = get_project_root()
    if dataset_path is None:
        dataset_path = root / "dataset" / "employee_attrition.csv"
    if output_dir is None:
        output_dir = root / "trained_models"
    output_dir.mkdir(parents=True, exist_ok=True)

    if not dataset_path.exists():
        raise FileNotFoundError(
            f"Dataset not found at {dataset_path}. Please place employee_attrition.csv in the dataset/ folder."
        )

    df = pd.read_csv(dataset_path)
    missing_cols = [c for c in ALL_FEATURES + [TARGET_COL] if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Dataset is missing required columns: {missing_cols}")

    X = df[ALL_FEATURES].copy()
    y = df[TARGET_COL].map({"Yes": 1, "No": 0})
    if y.isnull().any():
        raise ValueError("Target column 'Attrition' must contain only 'Yes' and 'No' values.")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=RANDOM_STATE, stratify=y
    )

    feature_defaults = {}
    for col in NUMERICAL_FEATURES:
        feature_defaults[col] = float(X_train[col].median())
    for col in CATEGORICAL_FEATURES:
        feature_defaults[col] = str(X_train[col].mode()[0])

    base_estimators = {
        "Logistic Regression": LogisticRegression(max_iter=1000, random_state=RANDOM_STATE),
        "Decision Tree": DecisionTreeClassifier(max_depth=6, min_samples_leaf=5, random_state=RANDOM_STATE),
        "Random Forest": RandomForestClassifier(
            n_estimators=200, max_depth=10, min_samples_leaf=3, random_state=RANDOM_STATE, n_jobs=-1
        ),
        "Gradient Boosting": GradientBoostingClassifier(
            n_estimators=150, learning_rate=0.08, max_depth=3, random_state=RANDOM_STATE
        ),
    }

    comparison_results = []
    for name, estimator in base_estimators.items():
        pipe = Pipeline(
            steps=[
                ("preprocessor", build_preprocessor()),
                ("classifier", estimator),
            ]
        )
        pipe.fit(X_train, y_train)
        metrics = evaluate_model(name, pipe, X_test, y_test)
        comparison_results.append(metrics)

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    stacking_clf = StackingClassifier(
        estimators=[
            ("lr", LogisticRegression(max_iter=1000, random_state=RANDOM_STATE)),
            ("dt", DecisionTreeClassifier(max_depth=6, min_samples_leaf=5, random_state=RANDOM_STATE)),
            (
                "rf",
                RandomForestClassifier(
                    n_estimators=200, max_depth=10, min_samples_leaf=3, random_state=RANDOM_STATE, n_jobs=-1
                ),
            ),
            (
                "gb",
                GradientBoostingClassifier(
                    n_estimators=150, learning_rate=0.08, max_depth=3, random_state=RANDOM_STATE
                ),
            ),
        ],
        final_estimator=LogisticRegression(max_iter=1000, random_state=RANDOM_STATE),
        cv=cv,
        stack_method="predict_proba",
        n_jobs=-1,
    )

    stacking_pipeline = Pipeline(
        steps=[
            ("preprocessor", build_preprocessor()),
            ("classifier", stacking_clf),
        ]
    )
    stacking_pipeline.fit(X_train, y_train)

    stacking_metrics = evaluate_model("Stacking Classifier", stacking_pipeline, X_test, y_test)
    comparison_results.append(stacking_metrics)

    preprocessor_fitted = stacking_pipeline.named_steps["preprocessor"]
    feature_names_out = preprocessor_fitted.get_feature_names_out()
    rf_fitted = stacking_pipeline.named_steps["classifier"].named_estimators_["rf"]
    importances = rf_fitted.feature_importances_
    top_features = sorted(
        [
            {"feature": str(fn).replace("num__", "").replace("cat__", ""), "importance": round(float(imp), 4)}
            for fn, imp in zip(feature_names_out, importances)
        ],
        key=lambda x: x["importance"],
        reverse=True,
    )[:15]

    training_date = datetime.now(timezone.utc).isoformat()
    artifact_payload = {
        "pipeline": stacking_pipeline,
        "version": MODEL_VERSION,
        "training_date": training_date,
        "numerical_features": NUMERICAL_FEATURES,
        "categorical_features": CATEGORICAL_FEATURES,
        "all_features": ALL_FEATURES,
        "feature_defaults": feature_defaults,
        "dataset_rows": int(len(df)),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
    }

    model_path = output_dir / "stacking_model.joblib"
    joblib.dump(artifact_payload, model_path)

    metrics_payload = {
        "model_name": "Stacking Classifier",
        "version": MODEL_VERSION,
        "training_date": training_date,
        "dataset_rows": int(len(df)),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "stacking_metrics": stacking_metrics,
        "comparison": comparison_results,
        "top_features": top_features,
    }
    metrics_path = output_dir / "model_metrics.json"
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(metrics_payload, f, indent=2)

    print(f"Saved Stacking model to {model_path}")
    print(f"Saved evaluation metrics to {metrics_path}")
    for m in comparison_results:
        print(
            f"  {m['model_name']:<20} | Acc: {m['accuracy']:.4f} | Prec: {m['precision']:.4f} "
            f"| Rec: {m['recall']:.4f} | F1: {m['f1_score']:.4f} | AUC: {m['roc_auc']:.4f}"
        )

    return metrics_payload


if __name__ == "__main__":
    train_and_save()
