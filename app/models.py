from datetime import date, datetime
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database import Base


class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)
    employee_code = Column(String(32), unique=True, nullable=False, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(160), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="employee")  # admin | hr | employee
    department = Column(String(80), nullable=False, default="Engineering")
    designation = Column(String(80), nullable=False, default="Software Engineer")
    joining_date = Column(Date, nullable=False, default=date.today)

    # CTC & Statutory Payroll Settings
    annual_ctc = Column(Float, nullable=False, default=600000.0)
    basic_pct = Column(Float, nullable=False, default=40.0)  # % of CTC
    hra_pct = Column(Float, nullable=False, default=50.0)  # % of Basic
    pf_enabled = Column(Boolean, nullable=False, default=True)
    pf_capped_15k = Column(Boolean, nullable=False, default=True)
    esi_enabled = Column(Boolean, nullable=False, default=False)
    professional_tax = Column(Float, nullable=False, default=200.0)
    tds_monthly = Column(Float, nullable=False, default=0.0)

    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    attendance_logs = relationship(
        "AttendanceLog", back_populates="employee", cascade="all, delete-orphan"
    )
    payslips = relationship(
        "Payslip", back_populates="employee", cascade="all, delete-orphan"
    )


class AttendancePolicy(Base):
    __tablename__ = "attendance_policies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False, default="Standard Office Attendance Policy")
    office_start_time = Column(String(5), nullable=False, default="09:30")
    office_end_time = Column(String(5), nullable=False, default="18:30")
    grace_minutes = Column(Integer, nullable=False, default=15)
    half_day_hours = Column(Float, nullable=False, default=4.5)
    full_day_hours = Column(Float, nullable=False, default=8.0)
    working_days = Column(String(64), nullable=False, default="Mon,Tue,Wed,Thu,Fri")
    monthly_paid_leaves = Column(Float, nullable=False, default=1.5)
    late_marks_for_half_day = Column(Integer, nullable=False, default=3)
    policy_summary = Column(Text, nullable=False, default="")
    is_active = Column(Boolean, nullable=False, default=True)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)


class WifiConfig(Base):
    __tablename__ = "wifi_configs"

    id = Column(Integer, primary_key=True, index=True)
    ssid_name = Column(String(100), nullable=False, default="maze 5g")
    alias_name = Column(String(100), nullable=False, default="maze 5")
    allowed_subnets = Column(
        Text, nullable=False, default="192.168.1.0/24,127.0.0.1/32,::1/128"
    )
    allowed_public_ips = Column(Text, nullable=False, default="")
    strict_mode = Column(Boolean, nullable=False, default=True)
    is_temporary = Column(Boolean, nullable=False, default=True)
    notes = Column(
        Text,
        nullable=False,
        default="Temporary company Wi-Fi attendance verification for maze 5g / maze 5.",
    )
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)


class AttendanceLog(Base):
    __tablename__ = "attendance_logs"
    __table_args__ = (
        UniqueConstraint("employee_id", "attendance_date", name="uq_employee_attendance_date"),
    )

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False, index=True)
    attendance_date = Column(Date, nullable=False, index=True)
    check_in_time = Column(DateTime, nullable=True)
    check_out_time = Column(DateTime, nullable=True)
    worked_hours = Column(Float, nullable=False, default=0.0)
    status = Column(String(24), nullable=False, default="Present")
    check_in_method = Column(String(32), nullable=False, default="QR-WiFi")
    client_ip = Column(String(64), nullable=False, default="")
    wifi_verified = Column(Boolean, nullable=False, default=False)
    wifi_ssid_matched = Column(String(100), nullable=False, default="")
    qr_token_id = Column(String(64), nullable=False, default="")
    notes = Column(Text, nullable=False, default="")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    employee = relationship("Employee", back_populates="attendance_logs")


class PayrollRun(Base):
    __tablename__ = "payroll_runs"

    id = Column(Integer, primary_key=True, index=True)
    month = Column(String(7), unique=True, nullable=False, index=True)  # YYYY-MM
    total_working_days = Column(Integer, nullable=False)
    processed_by_id = Column(Integer, ForeignKey("employees.id"), nullable=True)
    total_gross = Column(Float, nullable=False, default=0.0)
    total_pf_employee = Column(Float, nullable=False, default=0.0)
    total_pf_employer = Column(Float, nullable=False, default=0.0)
    total_deductions = Column(Float, nullable=False, default=0.0)
    total_net_pay = Column(Float, nullable=False, default=0.0)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    payslips = relationship("Payslip", back_populates="payroll_run", cascade="all, delete-orphan")


class Payslip(Base):
    __tablename__ = "payslips"
    __table_args__ = (
        UniqueConstraint("employee_id", "month", name="uq_employee_payslip_month"),
    )

    id = Column(Integer, primary_key=True, index=True)
    payroll_run_id = Column(Integer, ForeignKey("payroll_runs.id"), nullable=False, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False, index=True)
    month = Column(String(7), nullable=False, index=True)

    working_days = Column(Integer, nullable=False)
    present_days = Column(Float, nullable=False)
    late_days = Column(Integer, nullable=False, default=0)
    half_days = Column(Integer, nullable=False, default=0)
    lop_days = Column(Float, nullable=False, default=0.0)
    paid_days = Column(Float, nullable=False)

    annual_ctc = Column(Float, nullable=False)
    monthly_ctc = Column(Float, nullable=False)
    basic_pay = Column(Float, nullable=False)
    hra_pay = Column(Float, nullable=False)
    special_allowance = Column(Float, nullable=False)
    gross_earned = Column(Float, nullable=False)

    pf_employee = Column(Float, nullable=False)
    pf_employer = Column(Float, nullable=False)
    esi_employee = Column(Float, nullable=False, default=0.0)
    esi_employer = Column(Float, nullable=False, default=0.0)
    professional_tax = Column(Float, nullable=False, default=0.0)
    tds = Column(Float, nullable=False, default=0.0)
    lop_deduction = Column(Float, nullable=False, default=0.0)
    total_deductions = Column(Float, nullable=False)
    net_pay = Column(Float, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    payroll_run = relationship("PayrollRun", back_populates="payslips")
    employee = relationship("Employee", back_populates="payslips")
