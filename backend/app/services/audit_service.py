from sqlalchemy.orm import Session
from app.models.models import AuditLog


def log_action(db: Session, user_id: int | None, action: str) -> None:
    entry = AuditLog(user_id=user_id, action=action[:255])
    db.add(entry)
    db.commit()
