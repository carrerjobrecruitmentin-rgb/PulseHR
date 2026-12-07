from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, Field

EmailString = str


# --- Auth ---
class LoginRequest(BaseModel):
    email: str = Field(..., pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str


class EmployeeOut(BaseModel):
    id: int
    employee_code: str
    full_name: str
    email: str
    role: str
    department: str
    designation: str
    joining_date: date
    annual_ctc: float
    basic_pct: float
    hra_pct: float
    pf_enabled: bool
    pf_capped_15k: bool
    esi_enabled: bool
    professional_tax: float
    tds_monthly: float
    is_active: bool

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: EmployeeOut


class EmployeeCreate(BaseModel):
    employee_code: str = Field(..., min_length=2, max_length=32)
    full_name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(default="Welcome@123", min_length=6)
    role: str = Field(default="employee")
    department: str = Field(default="Engineering")
    designation: str = Field(default="Software Engineer")
    joining_date: date = Field(default_factory=date.today)
    annual_ctc: float = Field(default=600000.0, gt=0)
    basic_pct: float = Field(default=40.0, ge=20, le=70)
    hra_pct: float = Field(default=50.0, ge=0, le=100)
    pf_enabled: bool = True
    pf_capped_15k: bool = True
    esi_enabled: bool = False
    professional_tax: float = Field(default=200.0, ge=0)
    tds_monthly: float = Field(default=0.0, ge=0)


class EmployeeUpdate(BaseModel):
    full_name: Optional[str] = None
    role: Optional[str] = None
    department: Optional[str] = None
    designation: Optional[str] = None
    annual_ctc: Optional[float] = Field(default=None, gt=0)
    basic_pct: Optional[float] = Field(default=None, ge=20, le=70)
    hra_pct: Optional[float] = Field(default=None, ge=0, le=100)
    pf_enabled: Optional[bool] = None
    pf_capped_15k: Optional[bool] = None
    esi_enabled: Optional[bool] = None
    professional_tax: Optional[float] = Field(default=None, ge=0)
    tds_monthly: Optional[float] = Field(default=None, ge=0)
    is_active: Optional[bool] = None


# --- Attendance Policy ---
class AttendancePolicyOut(BaseModel):
    id: int
    name: str
    office_start_time: str
    office_end_time: str
    grace_minutes: int
    half_day_hours: float
    full_day_hours: float
    working_days: str
    monthly_paid_leaves: float
    late_marks_for_half_day: int
    policy_summary: str
    updated_at: datetime

    model_config = {"from_attributes": True}


class AttendancePolicyUpdate(BaseModel):
    name: Optional[str] = None
    office_start_time: Optional[str] = Field(default=None, pattern=r"^\d{2}:\d{2}$")
    office_end_time: Optional[str] = Field(default=None, pattern=r"^\d{2}:\d{2}$")
    grace_minutes: Optional[int] = Field(default=None, ge=0, le=120)
    half_day_hours: Optional[float] = Field(default=None, gt=0, le=12)
    full_day_hours: Optional[float] = Field(default=None, gt=0, le=16)
    working_days: Optional[str] = None
    monthly_paid_leaves: Optional[float] = Field(default=None, ge=0, le=10)
    late_marks_for_half_day: Optional[int] = Field(default=None, ge=1, le=15)
    policy_summary: Optional[str] = None


# --- Wi-Fi Config ---
class WifiConfigOut(BaseModel):
    id: int
    ssid_name: str
    alias_name: str
    allowed_subnets: str
    allowed_public_ips: str
    strict_mode: bool
    is_temporary: bool
    notes: str
    updated_at: datetime

    model_config = {"from_attributes": True}


class WifiConfigUpdate(BaseModel):
    ssid_name: Optional[str] = None
    alias_name: Optional[str] = None
    allowed_subnets: Optional[str] = None
    allowed_public_ips: Optional[str] = None
    strict_mode: Optional[bool] = None
    is_temporary: Optional[bool] = None
    notes: Optional[str] = None


class QrScanRequest(BaseModel):
    token: str
    employee_code: Optional[str] = None
    action: str = Field(default="auto")  # auto | check_in | check_out


class AttendanceLogOut(BaseModel):
    id: int
    employee_id: int
    employee_code: str = ""
    employee_name: str = ""
    department: str = ""
    attendance_date: date
    check_in_time: Optional[datetime]
    check_out_time: Optional[datetime]
    worked_hours: float
    status: str
    check_in_method: str
    client_ip: str
    wifi_verified: bool
    wifi_ssid_matched: str
    notes: str

    model_config = {"from_attributes": True}


# --- Payroll & CTC ---
class CtcCalculationRequest(BaseModel):
    annual_ctc: float = Field(..., gt=0)
    basic_pct: float = Field(default=40.0, ge=20, le=70)
    hra_pct: float = Field(default=50.0, ge=0, le=100)
    pf_enabled: bool = True
    pf_capped_15k: bool = True
    esi_enabled: bool = False
    professional_tax: float = Field(default=200.0, ge=0)
    tds_monthly: float = Field(default=0.0, ge=0)
    working_days: int = Field(default=22, ge=1, le=31)
    paid_days: float = Field(default=22.0, ge=0, le=31)


class CtcBreakdownOut(BaseModel):
    annual_ctc: float
    monthly_ctc: float
    basic_monthly: float
    hra_monthly: float
    special_allowance_monthly: float
    gross_monthly: float
    gross_earned: float
    pf_employee: float
    pf_employer: float
    esi_employee: float
    esi_employer: float
    professional_tax: float
    tds: float
    lop_deduction: float
    total_deductions: float
    net_pay: float
    annual_net_pay: float
    annual_pf_total: float


class PayrollRunRequest(BaseModel):
    month: str = Field(..., pattern=r"^\d{4}-\d{2}$")
    working_days: Optional[int] = Field(default=None, ge=1, le=31)


class PayslipOut(BaseModel):
    id: int
    payroll_run_id: int
    employee_id: int
    employee_code: str = ""
    employee_name: str = ""
    department: str = ""
    designation: str = ""
    month: str
    working_days: int
    present_days: float
    late_days: int
    half_days: int
    lop_days: float
    paid_days: float
    annual_ctc: float
    monthly_ctc: float
    basic_pay: float
    hra_pay: float
    special_allowance: float
    gross_earned: float
    pf_employee: float
    pf_employer: float
    esi_employee: float
    esi_employer: float
    professional_tax: float
    tds: float
    lop_deduction: float
    total_deductions: float
    net_pay: float
    created_at: datetime

    model_config = {"from_attributes": True}
