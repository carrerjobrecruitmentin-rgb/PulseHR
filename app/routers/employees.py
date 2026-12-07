from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth import get_current_user, hash_password, require_hr_or_admin
from app.database import get_db
from app.models import Employee
from app.schemas import EmployeeCreate, EmployeeOut, EmployeeUpdate

router = APIRouter(prefix="/api/employees", tags=["Employees"])


@router.get("", response_model=List[EmployeeOut])
def list_employees(
    db: Session = Depends(get_db),
    current_user: Employee = Depends(get_current_user),
):
    if current_user.role in ("admin", "hr"):
        return db.query(Employee).order_by(Employee.employee_code.asc()).all()
    return [current_user]


@router.get("/public-directory", response_model=List[dict])
def public_scan_directory(db: Session = Depends(get_db)):
    """Minimal employee code & name list for the office QR kiosk/mobile check-in selector."""
    rows = (
        db.query(Employee)
        .filter(Employee.is_active == True)
        .order_by(Employee.employee_code.asc())
        .all()
    )
    return [
        {
            "employee_code": e.employee_code,
            "full_name": e.full_name,
            "department": e.department,
        }
        for e in rows
    ]


@router.post("", response_model=EmployeeOut, status_code=status.HTTP_201_CREATED)
def create_employee(
    payload: EmployeeCreate,
    db: Session = Depends(get_db),
    _: Employee = Depends(require_hr_or_admin),
):
    code = payload.employee_code.strip().upper()
    email = payload.email.lower().strip()
    if db.query(Employee).filter(Employee.employee_code == code).first():
        raise HTTPException(status_code=400, detail=f"Employee code {code} already exists.")
    if db.query(Employee).filter(Employee.email == email).first():
        raise HTTPException(status_code=400, detail=f"Email {email} already exists.")

    emp = Employee(
        employee_code=code,
        full_name=payload.full_name.strip(),
        email=email,
        password_hash=hash_password(payload.password),
        role=payload.role if payload.role in ("admin", "hr", "employee") else "employee",
        department=payload.department,
        designation=payload.designation,
        joining_date=payload.joining_date,
        annual_ctc=payload.annual_ctc,
        basic_pct=payload.basic_pct,
        hra_pct=payload.hra_pct,
        pf_enabled=payload.pf_enabled,
        pf_capped_15k=payload.pf_capped_15k,
        esi_enabled=payload.esi_enabled,
        professional_tax=payload.professional_tax,
        tds_monthly=payload.tds_monthly,
    )
    db.add(emp)
    db.commit()
    db.refresh(emp)
    return emp


@router.put("/{employee_id}", response_model=EmployeeOut)
def update_employee(
    employee_id: int,
    payload: EmployeeUpdate,
    db: Session = Depends(get_db),
    _: Employee = Depends(require_hr_or_admin),
):
    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found.")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(emp, field, value)

    db.commit()
    db.refresh(emp)
    return emp


@router.delete("/{employee_id}")
def deactivate_employee(
    employee_id: int,
    db: Session = Depends(get_db),
    current_user: Employee = Depends(require_hr_or_admin),
):
    if current_user.id == employee_id:
        raise HTTPException(status_code=400, detail="Cannot deactivate your own account.")
    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found.")
    emp.is_active = False
    db.commit()
    return {"message": f"Employee {emp.employee_code} deactivated."}
