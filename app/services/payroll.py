import calendar
from datetime import date
from typing import Optional
from fpdf import FPDF
from sqlalchemy.orm import Session

from app.models import AttendanceLog, AttendancePolicy, Employee, PayrollRun, Payslip
from app.schemas import CtcBreakdownOut


DAY_MAP = {
    "Mon": 0,
    "Tue": 1,
    "Wed": 2,
    "Thu": 3,
    "Fri": 4,
    "Sat": 5,
    "Sun": 6,
}


def count_working_days_in_month(year: int, month: int, working_days_csv: str) -> int:
    allowed_weekdays = {
        DAY_MAP[d.strip()] for d in working_days_csv.split(",") if d.strip() in DAY_MAP
    }
    if not allowed_weekdays:
        allowed_weekdays = {0, 1, 2, 3, 4}
    _, num_days = calendar.monthrange(year, month)
    return sum(
        1 for day in range(1, num_days + 1) if date(year, month, day).weekday() in allowed_weekdays
    )


def calculate_ctc_breakdown(
    annual_ctc: float,
    basic_pct: float = 50.0,
    hra_pct: float = 0.0,
    pf_enabled: bool = True,
    pf_capped_15k: bool = True,
    esi_enabled: bool = False,
    professional_tax: float = 0.0,
    tds_monthly: float = 0.0,
    working_days: int = 22,
    paid_days: Optional[float] = None,
) -> CtcBreakdownOut:
    """
    Calculate monthly & annual Salary + PF Deduction breakdown from CTC.

    Formula:
      Monthly CTC = Annual CTC / 12
      Basic Salary = Monthly CTC * (basic_pct / 100)
      Employer PF (12%) = 12% of min(Basic, 15000) if capped else 12% of Basic
      Fixed Allowance = Monthly CTC - Basic - Employer PF
      Monthly Gross Salary = Basic + Fixed Allowance (pro-rated by paid_days / working_days)
      Employee PF Deduction (12%) = 12% of min(Basic Earned, 15000) if capped else 12% of Basic Earned
      Net In-Hand Salary = Gross Earned - Employee PF Deduction
    """
    if paid_days is None:
        paid_days = float(working_days)
    paid_days = max(0.0, min(float(paid_days), float(working_days)))

    monthly_ctc = round(annual_ctc / 12.0, 2)
    full_basic = round(monthly_ctc * (basic_pct / 100.0), 2)

    pf_wage_full = min(full_basic, 15000.0) if pf_capped_15k else full_basic
    full_pf_employer = round(pf_wage_full * 0.12, 2) if pf_enabled else 0.0

    target_gross = max(0.0, monthly_ctc - full_pf_employer)
    if full_basic > target_gross:
        full_basic = round(target_gross, 2)

    full_allowance = round(max(0.0, target_gross - full_basic), 2)
    full_gross = round(full_basic + full_allowance, 2)

    # Pro-rate by attendance (paid_days / working_days)
    ratio = paid_days / float(working_days) if working_days > 0 else 1.0
    basic_earned = round(full_basic * ratio, 2)
    allowance_earned = round(full_allowance * ratio, 2)
    gross_earned = round(basic_earned + allowance_earned, 2)
    lop_deduction = round(max(0.0, full_gross - gross_earned), 2)

    pf_wage_earned = min(basic_earned, 15000.0) if pf_capped_15k else basic_earned
    pf_employee = round(pf_wage_earned * 0.12, 2) if pf_enabled else 0.0
    pf_employer = round(pf_wage_earned * 0.12, 2) if pf_enabled else 0.0

    total_deductions = pf_employee
    net_pay = round(max(0.0, gross_earned - total_deductions), 2)

    return CtcBreakdownOut(
        annual_ctc=round(annual_ctc, 2),
        monthly_ctc=monthly_ctc,
        basic_monthly=basic_earned,
        hra_monthly=0.0,
        special_allowance_monthly=allowance_earned,
        gross_monthly=full_gross,
        gross_earned=gross_earned,
        pf_employee=pf_employee,
        pf_employer=pf_employer,
        esi_employee=0.0,
        esi_employer=0.0,
        professional_tax=0.0,
        tds=0.0,
        lop_deduction=lop_deduction,
        total_deductions=total_deductions,
        net_pay=net_pay,
        annual_net_pay=round(net_pay * 12.0, 2),
        annual_pf_total=round((pf_employee + pf_employer) * 12.0, 2),
    )


def run_monthly_payroll(
    db: Session,
    month: str,
    processed_by_id: Optional[int] = None,
    working_days_override: Optional[int] = None,
) -> PayrollRun:
    year_num, month_num = map(int, month.split("-"))
    policy = (
        db.query(AttendancePolicy)
        .filter(AttendancePolicy.is_active == True)
        .order_by(AttendancePolicy.id.desc())
        .first()
    )
    working_days_csv = policy.working_days if policy else "Mon,Tue,Wed,Thu,Fri"
    paid_leave_quota = policy.monthly_paid_leaves if policy else 1.5
    late_marks_per_half = policy.late_marks_for_half_day if policy else 3

    working_days = working_days_override or count_working_days_in_month(
        year_num, month_num, working_days_csv
    )
    working_days = max(1, working_days)

    _, last_day = calendar.monthrange(year_num, month_num)
    start_dt = date(year_num, month_num, 1)
    end_dt = date(year_num, month_num, last_day)

    existing_run = db.query(PayrollRun).filter(PayrollRun.month == month).first()
    if existing_run:
        db.query(Payslip).filter(Payslip.payroll_run_id == existing_run.id).delete()
        payroll_run = existing_run
        payroll_run.total_working_days = working_days
        payroll_run.processed_by_id = processed_by_id
    else:
        payroll_run = PayrollRun(
            month=month,
            total_working_days=working_days,
            processed_by_id=processed_by_id,
        )
        db.add(payroll_run)
        db.flush()

    employees = db.query(Employee).filter(Employee.is_active == True).all()

    total_gross = 0.0
    total_pf_emp = 0.0
    total_pf_empr = 0.0
    total_ded = 0.0
    total_net = 0.0

    for emp in employees:
        logs = (
            db.query(AttendanceLog)
            .filter(
                AttendanceLog.employee_id == emp.id,
                AttendanceLog.attendance_date >= start_dt,
                AttendanceLog.attendance_date <= end_dt,
            )
            .all()
        )

        if logs:
            present_full = sum(1 for l in logs if l.status in ("Present", "Late", "On-Leave"))
            late_days = sum(1 for l in logs if l.status == "Late")
            half_days = sum(1 for l in logs if l.status == "Half-Day")
            raw_present = present_full + (half_days * 0.5)
            late_penalty_days = (late_days // late_marks_per_half) * 0.5
            effective_days = min(
                float(working_days),
                max(0.0, raw_present + paid_leave_quota - late_penalty_days),
            )
            absent_count = sum(1 for l in logs if l.status == "Absent")
            if absent_count == 0 and len(logs) < working_days:
                unlogged_days = max(0, working_days - len(logs))
                effective_days = min(
                    float(working_days),
                    max(0.0, raw_present + unlogged_days - late_penalty_days),
                )
        else:
            raw_present = float(working_days)
            late_days = 0
            half_days = 0
            effective_days = float(working_days)

        lop_days = round(max(0.0, float(working_days) - effective_days), 2)
        paid_days = round(effective_days, 2)

        calc = calculate_ctc_breakdown(
            annual_ctc=emp.annual_ctc,
            basic_pct=emp.basic_pct,
            pf_enabled=emp.pf_enabled,
            pf_capped_15k=emp.pf_capped_15k,
            working_days=working_days,
            paid_days=paid_days,
        )

        payslip = Payslip(
            payroll_run_id=payroll_run.id,
            employee_id=emp.id,
            month=month,
            working_days=working_days,
            present_days=round(raw_present, 2),
            late_days=late_days,
            half_days=half_days,
            lop_days=lop_days,
            paid_days=paid_days,
            annual_ctc=calc.annual_ctc,
            monthly_ctc=calc.monthly_ctc,
            basic_pay=calc.basic_monthly,
            hra_pay=0.0,
            special_allowance=calc.special_allowance_monthly,
            gross_earned=calc.gross_earned,
            pf_employee=calc.pf_employee,
            pf_employer=calc.pf_employer,
            esi_employee=0.0,
            esi_employer=0.0,
            professional_tax=0.0,
            tds=0.0,
            lop_deduction=calc.lop_deduction,
            total_deductions=calc.total_deductions,
            net_pay=calc.net_pay,
        )
        db.add(payslip)

        total_gross += calc.gross_earned
        total_pf_emp += calc.pf_employee
        total_pf_empr += calc.pf_employer
        total_ded += calc.total_deductions
        total_net += calc.net_pay

    payroll_run.total_gross = round(total_gross, 2)
    payroll_run.total_pf_employee = round(total_pf_emp, 2)
    payroll_run.total_pf_employer = round(total_pf_empr, 2)
    payroll_run.total_deductions = round(total_ded, 2)
    payroll_run.total_net_pay = round(total_net, 2)

    db.commit()
    db.refresh(payroll_run)
    return payroll_run


def generate_payslip_pdf_bytes(payslip: Payslip) -> bytes:
    """Render a clean PDF salary & PF statement for an employee payslip."""
    emp = payslip.employee
    emp_code = emp.employee_code if emp else str(payslip.employee_id)
    emp_name = emp.full_name if emp else "Employee"
    dept = emp.department if emp else "-"
    desig = emp.designation if emp else "-"

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Header
    pdf.set_fill_color(15, 23, 42)
    pdf.rect(0, 0, 210, 32, "F")
    pdf.set_text_color(248, 250, 252)
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_xy(12, 8)
    pdf.cell(120, 8, "PulseHR Technologies")
    pdf.set_font("Helvetica", "", 11)
    pdf.set_xy(12, 18)
    pdf.cell(120, 6, f"Salary & PF Payslip for {payslip.month}")

    pdf.set_text_color(15, 23, 42)
    pdf.set_xy(12, 40)

    # Employee details box
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(95, 7, f"Employee: {emp_name} ({emp_code})")
    pdf.cell(90, 7, f"Month: {payslip.month}", ln=1)
    pdf.set_font("Helvetica", "", 10)
    pdf.set_x(12)
    pdf.cell(95, 6, f"Department: {dept}")
    pdf.cell(90, 6, f"Designation: {desig}", ln=1)
    pdf.set_x(12)
    pdf.cell(95, 6, f"Annual CTC: INR {payslip.annual_ctc:,.2f}")
    pdf.cell(90, 6, f"Monthly CTC: INR {payslip.monthly_ctc:,.2f}", ln=1)

    pdf.ln(4)
    pdf.set_fill_color(241, 245, 249)
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_x(12)
    pdf.cell(46, 8, f"Working Days: {payslip.working_days}", border=1, fill=True)
    pdf.cell(46, 8, f"Paid Days: {payslip.paid_days}", border=1, fill=True)
    pdf.cell(46, 8, f"Late / Half: {payslip.late_days} / {payslip.half_days}", border=1, fill=True)
    pdf.cell(48, 8, f"LOP Days: {payslip.lop_days}", border=1, fill=True, ln=1)

    pdf.ln(6)
    # Earnings & Deductions table
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_x(12)
    pdf.cell(93, 8, "Salary Earnings", border=1, fill=True)
    pdf.cell(93, 8, "PF Deductions", border=1, fill=True, ln=1)

    pdf.set_font("Helvetica", "", 10)
    rows = [
        ("Basic Salary", f"INR {payslip.basic_pay:,.2f}", "Employee PF (12%)", f"INR {payslip.pf_employee:,.2f}"),
        ("Fixed Allowance", f"INR {payslip.special_allowance:,.2f}", "Other Deductions", "INR 0.00"),
        ("Gross Salary Earned", f"INR {payslip.gross_earned:,.2f}", "Total Deductions", f"INR {payslip.total_deductions:,.2f}"),
    ]
    for idx, (e_lbl, e_val, d_lbl, d_val) in enumerate(rows):
        if idx == 2:
            pdf.set_font("Helvetica", "B", 10)
        pdf.set_x(12)
        pdf.cell(53, 8, e_lbl, border="LTB")
        pdf.cell(40, 8, e_val, border="RTB", align="R")
        pdf.cell(53, 8, d_lbl, border="LTB")
        pdf.cell(40, 8, d_val, border="RTB", align="R", ln=1)

    pdf.ln(6)
    pdf.set_fill_color(209, 250, 229)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_x(12)
    pdf.cell(186, 11, f"Net Take-Home Salary: INR {payslip.net_pay:,.2f}", border=1, fill=True, align="R", ln=1)

    pdf.ln(4)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(71, 85, 105)
    pdf.set_x(12)
    pdf.cell(
        186,
        6,
        f"Employer PF Contribution (part of CTC): INR {payslip.pf_employer:,.2f} / month. Generated by PulseHR.",
        ln=1,
    )

    return bytes(pdf.output())

