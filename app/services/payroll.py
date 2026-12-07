import calendar
from datetime import date
from typing import Optional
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
    basic_pct: float = 40.0,
    hra_pct: float = 50.0,
    pf_enabled: bool = True,
    pf_capped_15k: bool = True,
    esi_enabled: bool = False,
    professional_tax: float = 200.0,
    tds_monthly: float = 0.0,
    working_days: int = 22,
    paid_days: Optional[float] = None,
) -> CtcBreakdownOut:
    """
    Calculate monthly & annual CTC breakdown with PF, ESI, PT, TDS, and LOP pro-rating.

    Standard CTC structure:
      Monthly CTC = Annual CTC / 12
      Basic = Monthly CTC * (basic_pct / 100)
      HRA = Basic * (hra_pct / 100)
      Employer PF = 12% of min(Basic, 15000) if capped else 12% of Basic
      Employer ESI (if applicable and gross <= 21000) = 3.25% of Gross
      Special Allowance = balancing figure so Gross + Employer PF + Employer ESI == Monthly CTC
    """
    if paid_days is None:
        paid_days = float(working_days)
    paid_days = max(0.0, min(float(paid_days), float(working_days)))

    monthly_ctc = round(annual_ctc / 12.0, 2)
    full_basic = round(monthly_ctc * (basic_pct / 100.0), 2)
    full_hra = round(full_basic * (hra_pct / 100.0), 2)

    pf_wage_full = min(full_basic, 15000.0) if pf_capped_15k else full_basic
    full_pf_employer = round(pf_wage_full * 0.12, 2) if pf_enabled else 0.0

    # Target Gross before LOP (Monthly CTC minus Employer statutory contributions)
    target_gross = max(0.0, monthly_ctc - full_pf_employer)
    full_esi_employer = 0.0
    if esi_enabled and target_gross <= 21000.0:
        # Gross + 0.0325 * Gross = target_gross => Gross = target_gross / 1.0325
        target_gross = round(target_gross / 1.0325, 2)
        full_esi_employer = round(target_gross * 0.0325, 2)

    # Ensure Special Allowance stays >= 0; adjust Basic/HRA if extreme percentages chosen
    if full_basic + full_hra > target_gross:
        scale = target_gross / max(full_basic + full_hra, 1.0)
        full_basic = round(full_basic * scale, 2)
        full_hra = round(full_hra * scale, 2)

    full_special = round(max(0.0, target_gross - full_basic - full_hra), 2)
    full_gross = round(full_basic + full_hra + full_special, 2)

    # Pro-rate by attendance (paid_days / working_days)
    ratio = paid_days / float(working_days) if working_days > 0 else 1.0
    basic_earned = round(full_basic * ratio, 2)
    hra_earned = round(full_hra * ratio, 2)
    special_earned = round(full_special * ratio, 2)
    gross_earned = round(basic_earned + hra_earned + special_earned, 2)
    lop_deduction = round(max(0.0, full_gross - gross_earned), 2)

    pf_wage_earned = min(basic_earned, 15000.0) if pf_capped_15k else basic_earned
    pf_employee = round(pf_wage_earned * 0.12, 2) if pf_enabled else 0.0
    pf_employer = round(pf_wage_earned * 0.12, 2) if pf_enabled else 0.0

    esi_employee = (
        round(gross_earned * 0.0075, 2) if (esi_enabled and full_gross <= 21000.0) else 0.0
    )
    esi_employer = (
        round(gross_earned * 0.0325, 2) if (esi_enabled and full_gross <= 21000.0) else 0.0
    )

    pt_applied = round(professional_tax, 2) if gross_earned > 0 else 0.0
    tds_applied = round(tds_monthly, 2) if gross_earned > 0 else 0.0

    total_deductions = round(pf_employee + esi_employee + pt_applied + tds_applied, 2)
    net_pay = round(max(0.0, gross_earned - total_deductions), 2)

    return CtcBreakdownOut(
        annual_ctc=round(annual_ctc, 2),
        monthly_ctc=monthly_ctc,
        basic_monthly=basic_earned,
        hra_monthly=hra_earned,
        special_allowance_monthly=special_earned,
        gross_monthly=full_gross,
        gross_earned=gross_earned,
        pf_employee=pf_employee,
        pf_employer=pf_employer,
        esi_employee=esi_employee,
        esi_employer=esi_employer,
        professional_tax=pt_applied,
        tds=tds_applied,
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

        # If an employee has attendance logs for the month, compute exact paid days;
        # if no logs exist yet (e.g., new month projection), assume full attendance minus 0 LOP
        # unless marked Absent, while applying recorded late/half-day deductions.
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
            # Ensure logged work isn't penalized below actual half/full presence when no absent logs exist
            absent_count = sum(1 for l in logs if l.status == "Absent")
            if absent_count == 0 and len(logs) < working_days:
                # Partial month logged so far: treat unlogged future days as scheduled working days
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
            hra_pct=emp.hra_pct,
            pf_enabled=emp.pf_enabled,
            pf_capped_15k=emp.pf_capped_15k,
            esi_enabled=emp.esi_enabled,
            professional_tax=emp.professional_tax,
            tds_monthly=emp.tds_monthly,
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
            hra_pay=calc.hra_monthly,
            special_allowance=calc.special_allowance_monthly,
            gross_earned=calc.gross_earned,
            pf_employee=calc.pf_employee,
            pf_employer=calc.pf_employer,
            esi_employee=calc.esi_employee,
            esi_employer=calc.esi_employer,
            professional_tax=calc.professional_tax,
            tds=calc.tds,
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
