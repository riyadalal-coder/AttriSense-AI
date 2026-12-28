from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import relationship

from database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False, default="HR Manager")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    predictions = relationship("Prediction", back_populates="predictor_user")
    audit_logs = relationship("AuditLog", back_populates="user")


class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)
    employee_code = Column(String(50), unique=True, index=True, nullable=False)
    full_name = Column(String(150), nullable=True)
    age = Column(Integer, nullable=False)
    gender = Column(String(20), nullable=False, default="Male")
    department = Column(String(100), index=True, nullable=False)
    job_role = Column(String(100), index=True, nullable=False)
    education = Column(Integer, nullable=False, default=3)
    education_field = Column(String(100), nullable=False, default="Life Sciences")
    marital_status = Column(String(30), nullable=False, default="Married")
    monthly_income = Column(Float, nullable=False)
    job_level = Column(Integer, nullable=False, default=2)
    job_satisfaction = Column(Integer, nullable=False, default=3)
    environment_satisfaction = Column(Integer, nullable=False, default=3)
    relationship_satisfaction = Column(Integer, nullable=False, default=3)
    job_involvement = Column(Integer, nullable=False, default=3)
    work_life_balance = Column(Integer, nullable=False, default=3)
    years_at_company = Column(Integer, nullable=False, default=3)
    years_in_current_role = Column(Integer, nullable=False, default=2)
    years_since_last_promotion = Column(Integer, nullable=False, default=1)
    years_with_curr_manager = Column(Integer, nullable=False, default=2)
    total_working_years = Column(Integer, nullable=False, default=6)
    num_companies_worked = Column(Integer, nullable=False, default=1)
    training_times_last_year = Column(Integer, nullable=False, default=2)
    percent_salary_hike = Column(Integer, nullable=False, default=13)
    stock_option_level = Column(Integer, nullable=False, default=1)
    overtime = Column(String(10), nullable=False, default="No")
    business_travel = Column(String(50), nullable=False, default="Travel_Rarely")
    distance_from_home = Column(Integer, nullable=False, default=5)
    performance_rating = Column(Integer, nullable=False, default=3)
    actual_attrition = Column(String(10), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    predictions = relationship("Prediction", back_populates="employee", cascade="all, delete-orphan")


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id", ondelete="SET NULL"), nullable=True, index=True)
    employee_code_snapshot = Column(String(50), nullable=True, index=True)
    employee_name_snapshot = Column(String(150), nullable=True)
    department_snapshot = Column(String(100), nullable=True, index=True)
    predicted_class = Column(String(20), nullable=False)
    attrition_probability = Column(Float, nullable=False)
    risk_category = Column(String(20), index=True, nullable=False)
    contributing_factors_json = Column(Text, nullable=True)
    model_version = Column(String(50), nullable=False)
    predicted_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, index=True, nullable=False)

    employee = relationship("Employee", back_populates="predictions")
    predictor_user = relationship("User", back_populates="predictions")


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id = Column(Integer, primary_key=True, index=True)
    model_name = Column(String(100), nullable=False)
    version = Column(String(50), nullable=False)
    accuracy = Column(Float, nullable=False)
    precision = Column(Float, nullable=False)
    recall = Column(Float, nullable=False)
    f1_score = Column(Float, nullable=False)
    roc_auc = Column(Float, nullable=False)
    training_date = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, index=True, nullable=False)

    user = relationship("User", back_populates="audit_logs")


class AppSetting(Base):
    __tablename__ = "app_settings"

    key = Column(String(100), primary_key=True)
    value = Column(String(255), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


Index("ix_predictions_risk_created", Prediction.risk_category, Prediction.created_at)
