from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.auth import get_current_user, require_hr_or_admin
from app.database import get_db
from app.models import Employee, PayrollRun, Payslip
from app.schemas import CtcBreakdownOut, CtcCalculationRequest, PayrollRunRequest, PayslipOut
from app.services.payroll import (
    calculate_ctc_breakdown,
    generate_payslip_pdf_bytes,
    run_monthly_payroll,
)

router = APIRouter(prefix="/api/payroll", tags=["CTC & PF Payroll"])


def _serialize_payslip(p: Payslip) -> PayslipOut:
    return PayslipOut(
        id=p.id,
        payroll_run_id=p.payroll_run_id,
        employee_id=p.employee_id,
        employee_code=p.employee.employee_code if p.employee else "",
        employee_name=p.employee.full_name if p.employee else "",
        department=p.employee.department if p.employee else "",
        designation=p.employee.designation if p.employee else "",
        month=p.month,
        working_days=p.working_days,
        present_days=p.present_days,
        late_days=p.late_days,
        half_days=p.half_days,
        lop_days=p.lop_days,
        paid_days=p.paid_days,
        annual_ctc=p.annual_ctc,
        monthly_ctc=p.monthly_ctc,
        basic_pay=p.basic_pay,
        hra_pay=p.hra_pay,
        special_allowance=p.special_allowance,
        gross_earned=p.gross_earned,
        pf_employee=p.pf_employee,
        pf_employer=p.pf_employer,
        esi_employee=p.esi_employee,
        esi_employer=p.esi_employer,
        professional_tax=p.professional_tax,
        tds=p.tds,
        lop_deduction=p.lop_deduction,
        total_deductions=p.total_deductions,
        net_pay=p.net_pay,
        created_at=p.created_at,
    )


@router.post("/calculate-ctc", response_model=CtcBreakdownOut)
def calculate_ctc_preview(payload: CtcCalculationRequest):
    """Public/HR CTC & PF calculator endpoint."""
    return calculate_ctc_breakdown(
        annual_ctc=payload.annual_ctc,
        basic_pct=payload.basic_pct,
        hra_pct=payload.hra_pct,
        pf_enabled=payload.pf_enabled,
        pf_capped_15k=payload.pf_capped_15k,
        esi_enabled=payload.esi_enabled,
        professional_tax=payload.professional_tax,
        tds_monthly=payload.tds_monthly,
        working_days=payload.working_days,
        paid_days=payload.paid_days,
    )


@router.post("/run")
def execute_monthly_payroll(
    payload: PayrollRunRequest,
    db: Session = Depends(get_db),
    current_user: Employee = Depends(require_hr_or_admin),
):
    run = run_monthly_payroll(
        db=db,
        month=payload.month,
        processed_by_id=current_user.id,
        working_days_override=payload.working_days,
    )
    payslips = (
        db.query(Payslip)
        .filter(Payslip.payroll_run_id == run.id)
        .order_by(Payslip.employee_id.asc())
        .all()
    )
    return {
        "run": {
            "id": run.id,
            "month": run.month,
            "total_working_days": run.total_working_days,
            "total_gross": run.total_gross,
            "total_pf_employee": run.total_pf_employee,
            "total_pf_employer": run.total_pf_employer,
            "total_deductions": run.total_deductions,
            "total_net_pay": run.total_net_pay,
            "created_at": run.created_at,
        },
        "payslips": [_serialize_payslip(p) for p in payslips],
    }


@router.get("/runs")
def list_payroll_runs(
    db: Session = Depends(get_db),
    _: Employee = Depends(require_hr_or_admin),
):
    runs = db.query(PayrollRun).order_by(PayrollRun.month.desc()).all()
    return [
        {
            "id": r.id,
            "month": r.month,
            "total_working_days": r.total_working_days,
            "total_gross": r.total_gross,
            "total_pf_employee": r.total_pf_employee,
            "total_pf_employer": r.total_pf_employer,
            "total_deductions": r.total_deductions,
            "total_net_pay": r.total_net_pay,
            "created_at": r.created_at,
        }
        for r in runs
    ]


@router.get("/payslips", response_model=List[PayslipOut])
def list_payslips(
    month: Optional[str] = Query(default=None, pattern=r"^\d{4}-\d{2}$"),
    db: Session = Depends(get_db),
    current_user: Employee = Depends(get_current_user),
):
    query = db.query(Payslip).order_by(Payslip.month.desc(), Payslip.employee_id.asc())
    if current_user.role not in ("admin", "hr"):
        query = query.filter(Payslip.employee_id == current_user.id)
    if month:
        query = query.filter(Payslip.month == month)
    return [_serialize_payslip(p) for p in query.all()]


@router.get("/payslips/{payslip_id}", response_model=PayslipOut)
def get_payslip(
    payslip_id: int,
    db: Session = Depends(get_db),
    current_user: Employee = Depends(get_current_user),
):
    p = db.query(Payslip).filter(Payslip.id == payslip_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Payslip not found.")
    if current_user.role not in ("admin", "hr") and p.employee_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied.")
    return _serialize_payslip(p)


@router.get("/payslips/{payslip_id}/download")
def download_payslip_pdf(
    payslip_id: int,
    db: Session = Depends(get_db),
    current_user: Employee = Depends(get_current_user),
):
    p = db.query(Payslip).filter(Payslip.id == payslip_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Payslip not found.")
    if current_user.role not in ("admin", "hr") and p.employee_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied.")

    pdf_bytes = generate_payslip_pdf_bytes(p)
    emp_code = p.employee.employee_code if p.employee else str(p.employee_id)
    filename = f"payslip-{emp_code}-{p.month}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
