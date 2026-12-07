from datetime import date, datetime, timedelta, timezone
from typing import List, Optional
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth import get_current_user, get_current_user_optional, require_hr_or_admin
from app.config import get_settings
from app.database import get_db
from app.models import AttendanceLog, AttendancePolicy, Employee, WifiConfig
from app.schemas import (
    AttendanceLogOut,
    AttendancePolicyOut,
    AttendancePolicyUpdate,
    QrScanRequest,
    WifiConfigOut,
    WifiConfigUpdate,
)
from app.services.qr_wifi import (
    generate_qr_png_base64,
    generate_qr_token,
    get_client_ip,
    get_local_lan_ip,
    resolve_public_base_url,
    verify_qr_token,
    verify_wifi_network,
)

router = APIRouter(prefix="/api/attendance", tags=["Attendance & QR Wi-Fi"])


def _get_or_create_policy(db: Session) -> AttendancePolicy:
    policy = (
        db.query(AttendancePolicy)
        .filter(AttendancePolicy.is_active == True)
        .order_by(AttendancePolicy.id.desc())
        .first()
    )
    if not policy:
        policy = AttendancePolicy()
        db.add(policy)
        db.commit()
        db.refresh(policy)
    return policy


def _get_or_create_wifi(db: Session) -> WifiConfig:
    cfg = db.query(WifiConfig).order_by(WifiConfig.id.desc()).first()
    if not cfg:
        cfg = WifiConfig()
        db.add(cfg)
        db.commit()
        db.refresh(cfg)
    return cfg


def _serialize_log(log: AttendanceLog) -> AttendanceLogOut:
    return AttendanceLogOut(
        id=log.id,
        employee_id=log.employee_id,
        employee_code=log.employee.employee_code if log.employee else "",
        employee_name=log.employee.full_name if log.employee else "",
        department=log.employee.department if log.employee else "",
        attendance_date=log.attendance_date,
        check_in_time=log.check_in_time,
        check_out_time=log.check_out_time,
        worked_hours=log.worked_hours,
        status=log.status,
        check_in_method=log.check_in_method,
        client_ip=log.client_ip,
        wifi_verified=log.wifi_verified,
        wifi_ssid_matched=log.wifi_ssid_matched,
        notes=log.notes,
    )


@router.get("/policy", response_model=AttendancePolicyOut)
def get_attendance_policy(db: Session = Depends(get_db)):
    return _get_or_create_policy(db)


@router.put("/policy", response_model=AttendancePolicyOut)
def update_attendance_policy(
    payload: AttendancePolicyUpdate,
    db: Session = Depends(get_db),
    _: Employee = Depends(require_hr_or_admin),
):
    policy = _get_or_create_policy(db)
    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(policy, field, val)
    db.commit()
    db.refresh(policy)
    return policy


@router.get("/wifi-config")
def get_wifi_config(request: Request, db: Session = Depends(get_db)):
    cfg = _get_or_create_wifi(db)
    diag = verify_wifi_network(request, cfg)
    return {
        "config": WifiConfigOut.model_validate(cfg),
        "live_check": diag,
        "server_lan_ip": get_local_lan_ip(),
    }


@router.put("/wifi-config", response_model=WifiConfigOut)
def update_wifi_config(
    payload: WifiConfigUpdate,
    db: Session = Depends(get_db),
    _: Employee = Depends(require_hr_or_admin),
):
    cfg = _get_or_create_wifi(db)
    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(cfg, field, val)
    db.commit()
    db.refresh(cfg)
    return cfg


@router.post("/wifi-config/bind-current-ip")
def bind_current_wifi_ip(
    request: Request,
    db: Session = Depends(get_db),
    _: Employee = Depends(require_hr_or_admin),
):
    """
    Bind the admin's current public/gateway IP to allowed_public_ips.
    Useful when deployed to cloud hosting while connected to company Wi-Fi (maze 5g).
    """
    cfg = _get_or_create_wifi(db)
    client_ip = get_client_ip(request)
    existing = [p.strip() for p in (cfg.allowed_public_ips or "").split(",") if p.strip()]
    if client_ip not in existing:
        existing.append(client_ip)
        cfg.allowed_public_ips = ",".join(existing)
        db.commit()
        db.refresh(cfg)
    return {
        "message": f"Bound IP {client_ip} to company Wi-Fi '{cfg.ssid_name}'.",
        "config": WifiConfigOut.model_validate(cfg),
    }


@router.get("/qr")
def get_live_attendance_qr(request: Request, db: Session = Depends(get_db)):
    cfg = _get_or_create_wifi(db)
    token_data = generate_qr_token(ssid_name=cfg.ssid_name)
    base_url = resolve_public_base_url(request)
    scan_url = f"{base_url}/app/scan?token={token_data['token']}"
    qr_image = generate_qr_png_base64(scan_url)
    return {
        "token": token_data["token"],
        "jti": token_data["jti"],
        "issued_at": token_data["issued_at"],
        "expires_at": token_data["expires_at"],
        "ttl_seconds": token_data["ttl_seconds"],
        "scan_url": scan_url,
        "qr_image_base64": qr_image,
        "wifi_ssid": cfg.ssid_name,
        "wifi_alias": cfg.alias_name,
        "strict_mode": cfg.strict_mode,
        "server_lan_ip": get_local_lan_ip(),
    }


@router.post("/scan")
def scan_qr_attendance(
    payload: QrScanRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: Optional[Employee] = Depends(get_current_user_optional),
):
    # 1. Verify QR token authenticity & expiry
    token_ok, token_payload, token_msg = verify_qr_token(payload.token)
    if not token_ok:
        raise HTTPException(status_code=400, detail=token_msg)

    # 2. Verify Wi-Fi network (maze 5g / maze 5)
    wifi_cfg = _get_or_create_wifi(db)
    wifi_check = verify_wifi_network(request, wifi_cfg)
    if not wifi_check["verified"]:
        raise HTTPException(
            status_code=403,
            detail={
                "error": "WIFI_VERIFICATION_FAILED",
                "message": wifi_check["reason"],
                "wifi_check": wifi_check,
            },
        )

    # 3. Resolve employee (Admin/HR can specify employee_code for testing/kiosk; otherwise use current_user)
    if current_user and current_user.role in ("admin", "hr") and payload.employee_code:
        employee = (
            db.query(Employee)
            .filter(
                Employee.employee_code == payload.employee_code.strip().upper(),
                Employee.is_active == True,
            )
            .first()
        )
        if not employee:
            raise HTTPException(
                status_code=404,
                detail=f"Active employee '{payload.employee_code}' not found.",
            )
    else:
        employee = current_user
        if not employee:
            if not payload.employee_code:
                raise HTTPException(
                    status_code=400,
                    detail="Please enter your Employee Code (e.g. EMP003) or log in to mark attendance.",
                )
            employee = (
                db.query(Employee)
                .filter(
                    Employee.employee_code == payload.employee_code.strip().upper(),
                    Employee.is_active == True,
                )
                .first()
            )
            if not employee:
                raise HTTPException(
                    status_code=404,
                    detail=f"Active employee '{payload.employee_code}' not found.",
                )

    policy = _get_or_create_policy(db)
    settings = get_settings()
    try:
        tz = ZoneInfo(settings.app_timezone)
    except Exception:
        tz = timezone(timedelta(hours=5, minutes=30))
    now = datetime.now(tz).replace(tzinfo=None)
    today = now.date()

    log = (
        db.query(AttendanceLog)
        .filter(
            AttendanceLog.employee_id == employee.id,
            AttendanceLog.attendance_date == today,
        )
        .first()
    )

    action = payload.action.lower()
    if action == "auto":
        action = "check_out" if (log and log.check_in_time and not log.check_out_time) else "check_in"

    if action == "check_in":
        if log and log.check_in_time:
            return {
                "status": "already_checked_in",
                "message": f"{employee.full_name} already checked in today at {log.check_in_time.strftime('%H:%M')}.",
                "wifi_check": wifi_check,
                "log": _serialize_log(log),
            }

        start_dt = datetime.combine(
            today, datetime.strptime(policy.office_start_time, "%H:%M").time()
        )
        grace_cutoff = start_dt + timedelta(minutes=policy.grace_minutes)
        att_status = "Late" if now > grace_cutoff else "Present"

        if not log:
            log = AttendanceLog(
                employee_id=employee.id,
                attendance_date=today,
            )
            db.add(log)

        log.check_in_time = now
        log.status = att_status
        log.check_in_method = "QR-WiFi"
        log.client_ip = wifi_check["client_ip"]
        log.wifi_verified = True
        log.wifi_ssid_matched = wifi_cfg.ssid_name
        log.qr_token_id = str(token_payload.get("jti", ""))
        log.notes = f"Checked in via QR on {wifi_cfg.ssid_name} ({wifi_check['matched_rule']})"

        db.commit()
        db.refresh(log)
        return {
            "status": "checked_in",
            "message": f"Check-In recorded for {employee.full_name} ({att_status}) on Wi-Fi '{wifi_cfg.ssid_name}'.",
            "wifi_check": wifi_check,
            "log": _serialize_log(log),
        }

    # Check-Out flow
    if not log or not log.check_in_time:
        raise HTTPException(
            status_code=400,
            detail=f"No check-in found today for {employee.full_name}. Please check in first.",
        )
    if log.check_out_time:
        return {
            "status": "already_checked_out",
            "message": f"{employee.full_name} already checked out today at {log.check_out_time.strftime('%H:%M')}.",
            "wifi_check": wifi_check,
            "log": _serialize_log(log),
        }

    log.check_out_time = now
    worked = round((now - log.check_in_time).total_seconds() / 3600.0, 2)
    log.worked_hours = worked
    if worked < policy.half_day_hours:
        log.status = "Half-Day"
    log.notes = f"{log.notes} | Checked out at {now.strftime('%H:%M')} ({worked} hrs)"

    db.commit()
    db.refresh(log)
    return {
        "status": "checked_out",
        "message": f"Check-Out recorded for {employee.full_name}. Worked {worked} hrs today.",
        "wifi_check": wifi_check,
        "log": _serialize_log(log),
    }


@router.get("/logs", response_model=List[AttendanceLogOut])
def list_attendance_logs(
    month: Optional[str] = Query(default=None, pattern=r"^\d{4}-\d{2}$"),
    attendance_date: Optional[date] = Query(default=None),
    employee_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: Employee = Depends(get_current_user),
):
    query = db.query(AttendanceLog).order_by(
        AttendanceLog.attendance_date.desc(), AttendanceLog.id.desc()
    )
    if current_user.role not in ("admin", "hr"):
        query = query.filter(AttendanceLog.employee_id == current_user.id)
    elif employee_id is not None:
        query = query.filter(AttendanceLog.employee_id == employee_id)

    if attendance_date is not None:
        query = query.filter(AttendanceLog.attendance_date == attendance_date)

    logs = query.limit(500).all()
    if month:
        logs = [l for l in logs if l.attendance_date.strftime("%Y-%m") == month]
    return [_serialize_log(l) for l in logs]


class ManualAttendanceRequest(BaseModel):
    employee_id: int
    attendance_date: date
    status: str = "Present"
    worked_hours: float = 8.0
    notes: str = "Manual HR entry"


@router.post("/manual", response_model=AttendanceLogOut)
def upsert_manual_attendance(
    payload: ManualAttendanceRequest,
    db: Session = Depends(get_db),
    _: Employee = Depends(require_hr_or_admin),
):
    emp = db.query(Employee).filter(Employee.id == payload.employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found.")

    log = (
        db.query(AttendanceLog)
        .filter(
            AttendanceLog.employee_id == payload.employee_id,
            AttendanceLog.attendance_date == payload.attendance_date,
        )
        .first()
    )
    if not log:
        log = AttendanceLog(
            employee_id=payload.employee_id,
            attendance_date=payload.attendance_date,
        )
        db.add(log)

    log.status = payload.status
    log.worked_hours = payload.worked_hours
    log.check_in_method = "Manual"
    log.notes = payload.notes
    db.commit()
    db.refresh(log)
    return _serialize_log(log)
