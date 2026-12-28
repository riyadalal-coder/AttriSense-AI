from datetime import datetime
from typing import Any, List, Optional
from pydantic import BaseModel, EmailStr, Field


class UserRegister(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    role: str = Field(default="HR Manager", pattern="^(Admin|HR Manager)$")


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=6, max_length=128)


class UserResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: str
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class EmployeeBase(BaseModel):
    employee_code: str = Field(..., min_length=1, max_length=50)
    full_name: Optional[str] = Field(default=None, max_length=150)
    age: int = Field(..., ge=18, le=80)
    gender: str = Field(default="Male", pattern="^(Male|Female)$")
    department: str = Field(..., min_length=2, max_length=100)
    job_role: str = Field(..., min_length=2, max_length=100)
    education: int = Field(default=3, ge=1, le=5)
    education_field: str = Field(default="Life Sciences", max_length=100)
    marital_status: str = Field(default="Married", pattern="^(Single|Married|Divorced)$")
    monthly_income: float = Field(..., gt=0)
    job_level: int = Field(default=2, ge=1, le=5)
    job_satisfaction: int = Field(default=3, ge=1, le=4)
    environment_satisfaction: int = Field(default=3, ge=1, le=4)
    relationship_satisfaction: int = Field(default=3, ge=1, le=4)
    job_involvement: int = Field(default=3, ge=1, le=4)
    work_life_balance: int = Field(default=3, ge=1, le=4)
    years_at_company: int = Field(default=3, ge=0, le=60)
    years_in_current_role: int = Field(default=2, ge=0, le=60)
    years_since_last_promotion: int = Field(default=1, ge=0, le=60)
    years_with_curr_manager: int = Field(default=2, ge=0, le=60)
    total_working_years: int = Field(default=6, ge=0, le=65)
    num_companies_worked: int = Field(default=1, ge=0, le=20)
    training_times_last_year: int = Field(default=2, ge=0, le=20)
    percent_salary_hike: int = Field(default=13, ge=0, le=100)
    stock_option_level: int = Field(default=1, ge=0, le=3)
    overtime: str = Field(default="No", pattern="^(Yes|No)$")
    business_travel: str = Field(
        default="Travel_Rarely",
        pattern="^(Travel_Rarely|Travel_Frequently|Non-Travel)$",
    )
    distance_from_home: int = Field(default=5, ge=0, le=200)
    performance_rating: int = Field(default=3, ge=1, le=4)
    actual_attrition: Optional[str] = Field(default=None, pattern="^(Yes|No)$")


class EmployeeCreate(EmployeeBase):
    pass


class EmployeeUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, max_length=150)
    age: Optional[int] = Field(default=None, ge=18, le=80)
    gender: Optional[str] = Field(default=None, pattern="^(Male|Female)$")
    department: Optional[str] = Field(default=None, min_length=2, max_length=100)
    job_role: Optional[str] = Field(default=None, min_length=2, max_length=100)
    education: Optional[int] = Field(default=None, ge=1, le=5)
    education_field: Optional[str] = Field(default=None, max_length=100)
    marital_status: Optional[str] = Field(default=None, pattern="^(Single|Married|Divorced)$")
    monthly_income: Optional[float] = Field(default=None, gt=0)
    job_level: Optional[int] = Field(default=None, ge=1, le=5)
    job_satisfaction: Optional[int] = Field(default=None, ge=1, le=4)
    environment_satisfaction: Optional[int] = Field(default=None, ge=1, le=4)
    relationship_satisfaction: Optional[int] = Field(default=None, ge=1, le=4)
    job_involvement: Optional[int] = Field(default=None, ge=1, le=4)
    work_life_balance: Optional[int] = Field(default=None, ge=1, le=4)
    years_at_company: Optional[int] = Field(default=None, ge=0, le=60)
    years_in_current_role: Optional[int] = Field(default=None, ge=0, le=60)
    years_since_last_promotion: Optional[int] = Field(default=None, ge=0, le=60)
    years_with_curr_manager: Optional[int] = Field(default=None, ge=0, le=60)
    total_working_years: Optional[int] = Field(default=None, ge=0, le=65)
    num_companies_worked: Optional[int] = Field(default=None, ge=0, le=20)
    training_times_last_year: Optional[int] = Field(default=None, ge=0, le=20)
    percent_salary_hike: Optional[int] = Field(default=None, ge=0, le=100)
    stock_option_level: Optional[int] = Field(default=None, ge=0, le=3)
    overtime: Optional[str] = Field(default=None, pattern="^(Yes|No)$")
    business_travel: Optional[str] = Field(
        default=None,
        pattern="^(Travel_Rarely|Travel_Frequently|Non-Travel)$",
    )
    distance_from_home: Optional[int] = Field(default=None, ge=0, le=200)
    performance_rating: Optional[int] = Field(default=None, ge=1, le=4)
    actual_attrition: Optional[str] = Field(default=None, pattern="^(Yes|No)$")


class EmployeeResponse(EmployeeBase):
    id: int
    created_at: datetime
    updated_at: datetime
    latest_prediction: Optional[dict[str, Any]] = None

    model_config = {"from_attributes": True}


class EmployeeListResponse(BaseModel):
    items: List[EmployeeResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class PredictionInput(BaseModel):
    employee_id: Optional[int] = None
    employee_code: Optional[str] = None
    full_name: Optional[str] = None
    age: int = Field(..., ge=18, le=80)
    gender: str = Field(default="Male")
    department: str
    job_role: str
    education: int = Field(default=3, ge=1, le=5)
    education_field: str = Field(default="Life Sciences")
    marital_status: str = Field(default="Married")
    monthly_income: float = Field(..., gt=0)
    job_level: int = Field(default=2, ge=1, le=5)
    job_satisfaction: int = Field(default=3, ge=1, le=4)
    environment_satisfaction: int = Field(default=3, ge=1, le=4)
    relationship_satisfaction: int = Field(default=3, ge=1, le=4)
    job_involvement: int = Field(default=3, ge=1, le=4)
    work_life_balance: int = Field(default=3, ge=1, le=4)
    years_at_company: int = Field(default=3, ge=0, le=60)
    years_in_current_role: int = Field(default=2, ge=0, le=60)
    years_since_last_promotion: int = Field(default=1, ge=0, le=60)
    years_with_curr_manager: int = Field(default=2, ge=0, le=60)
    total_working_years: int = Field(default=6, ge=0, le=65)
    num_companies_worked: int = Field(default=1, ge=0, le=20)
    training_times_last_year: int = Field(default=2, ge=0, le=20)
    percent_salary_hike: int = Field(default=13, ge=0, le=100)
    stock_option_level: int = Field(default=1, ge=0, le=3)
    overtime: str = Field(default="No")
    business_travel: str = Field(default="Travel_Rarely")
    distance_from_home: int = Field(default=5, ge=0, le=200)
    performance_rating: int = Field(default=3, ge=1, le=4)


class ContributingFactor(BaseModel):
    feature: str
    label: str
    impact: float


class PredictionResultResponse(BaseModel):
    id: Optional[int] = None
    employee_id: Optional[int] = None
    employee_code_snapshot: Optional[str] = None
    employee_name_snapshot: Optional[str] = None
    department_snapshot: Optional[str] = None
    predicted_class: str
    attrition_probability: float
    risk_category: str
    contributing_factors: List[ContributingFactor]
    hr_guidance: List[str]
    model_version: str
    created_at: Optional[datetime] = None


class PredictionHistoryItem(BaseModel):
    id: int
    employee_id: Optional[int] = None
    employee_code_snapshot: Optional[str] = None
    employee_name_snapshot: Optional[str] = None
    department_snapshot: Optional[str] = None
    predicted_class: str
    attrition_probability: float
    risk_category: str
    contributing_factors: List[ContributingFactor] = []
    model_version: str
    predicted_by: Optional[int] = None
    created_at: datetime


class PredictionHistoryListResponse(BaseModel):
    items: List[PredictionHistoryItem]
    total: int
    page: int
    page_size: int
    total_pages: int


class ThresholdSettings(BaseModel):
    low_risk_threshold: float = Field(..., ge=0.05, le=0.50)
    high_risk_threshold: float = Field(..., ge=0.50, le=0.95)
    decision_threshold: float = Field(..., ge=0.10, le=0.90)
