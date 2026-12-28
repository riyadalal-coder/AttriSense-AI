from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.models import AppSetting


def get_thresholds(db: Session) -> dict[str, float]:
    rows = db.query(AppSetting).all()
    mapping = {r.key: r.value for r in rows}
    return {
        "low_risk_threshold": float(mapping.get("low_risk_threshold", settings.LOW_RISK_THRESHOLD)),
        "high_risk_threshold": float(mapping.get("high_risk_threshold", settings.HIGH_RISK_THRESHOLD)),
        "decision_threshold": float(mapping.get("decision_threshold", settings.DECISION_THRESHOLD)),
    }


def update_thresholds(db: Session, low: float, high: float, decision: float) -> dict[str, float]:
    updates = {
        "low_risk_threshold": str(low),
        "high_risk_threshold": str(high),
        "decision_threshold": str(decision),
    }
    for k, v in updates.items():
        row = db.query(AppSetting).filter(AppSetting.key == k).first()
        if row:
            row.value = v
        else:
            db.add(AppSetting(key=k, value=v))
    db.commit()
    return get_thresholds(db)
