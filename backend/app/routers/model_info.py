from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_admin
from app.ml.predictor import predictor
from app.models.models import User
from app.schemas.schemas import ThresholdSettings
from app.services.audit_service import log_action
from app.services.settings_service import get_thresholds, update_thresholds
from database import get_db

router = APIRouter(prefix="/api/model", tags=["Model & Settings"])


@router.get("/performance")
def get_model_performance(_: User = Depends(get_current_user)):
    metrics = predictor.get_metrics()
    return {
        "model_name": metrics.get("model_name", "Stacking Classifier"),
        "version": metrics.get("version", predictor.version),
        "training_date": metrics.get("training_date"),
        "dataset_rows": metrics.get("dataset_rows"),
        "train_rows": metrics.get("train_rows"),
        "test_rows": metrics.get("test_rows"),
        "stacking_metrics": metrics.get("stacking_metrics", {}),
        "top_features": metrics.get("top_features", []),
    }


@router.get("/comparison")
def get_model_comparison(_: User = Depends(get_current_user)):
    metrics = predictor.get_metrics()
    return {"models": metrics.get("comparison", [])}


@router.get("/thresholds", response_model=ThresholdSettings)
def read_thresholds(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return get_thresholds(db)


@router.put("/thresholds", response_model=ThresholdSettings)
def save_thresholds(
    payload: ThresholdSettings,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    if payload.low_risk_threshold >= payload.high_risk_threshold:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Low risk threshold must be lower than high risk threshold.",
        )

    updated = update_thresholds(
        db,
        low=payload.low_risk_threshold,
        high=payload.high_risk_threshold,
        decision=payload.decision_threshold,
    )
    log_action(
        db,
        current_user.id,
        (
            f"Updated risk thresholds (low={payload.low_risk_threshold}, "
            f"high={payload.high_risk_threshold}, decision={payload.decision_threshold})"
        ),
    )
    return updated
