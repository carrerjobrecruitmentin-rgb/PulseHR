from datetime import date, datetime, timedelta
from sqlalchemy.orm import Session

from app.auth import hash_password
from app.config import get_settings
from app.models import AttendanceLog, AttendancePolicy, Employee, PayrollRun, WifiConfig
from app.services.payroll import run_monthly_payroll
from app.services.qr_wifi import get_local_lan_ip


def seed_initial_data(db: Session) -> None:
    settings = get_settings()

    if db.query(Employee).count() == 0:
        employees = [
            Employee(
                employee_code="EMP001",
                full_name="Vikram Mehta",
                email="admin@pulsehr.local",
                password_hash=hash_password("Admin@123"),
                role="admin",
                department="Management",
                designation="HR & Operations Director",
                joining_date=date(2024, 1, 15),
                annual_ctc=1200000.0,
                basic_pct=50.0,
                hra_pct=0.0,
                pf_enabled=True,
                pf_capped_15k=True,
                esi_enabled=False,
                professional_tax=0.0,
                tds_monthly=0.0,
            ),
            Employee(
                employee_code="EMP002",
                full_name="Ananya Sharma",
                email="hr@pulsehr.local",
                password_hash=hash_password("Hr@12345"),
                role="hr",
                department="People & Culture",
                designation="HR Manager",
                joining_date=date(2024, 4, 1),
                annual_ctc=840000.0,
                basic_pct=50.0,
                hra_pct=0.0,
                pf_enabled=True,
                pf_capped_15k=True,
                esi_enabled=False,
                professional_tax=0.0,
                tds_monthly=0.0,
            ),
            Employee(
                employee_code="EMP003",
                full_name="Aarav Patel",
                email="aarav@pulsehr.local",
                password_hash=hash_password("Emp@1234"),
                role="employee",
                department="Engineering",
                designation="Python Backend Developer",
                joining_date=date(2025, 2, 10),
                annual_ctc=600000.0,
                basic_pct=50.0,
                hra_pct=0.0,
                pf_enabled=True,
                pf_capped_15k=True,
                esi_enabled=False,
                professional_tax=0.0,
                tds_monthly=0.0,
            ),
            Employee(
                employee_code="EMP004",
                full_name="Priya Nair",
                email="priya@pulsehr.local",
                password_hash=hash_password("Emp@1234"),
                role="employee",
                department="Product",
                designation="Frontend React Engineer",
                joining_date=date(2025, 6, 1),
                annual_ctc=720000.0,
                basic_pct=50.0,
                hra_pct=0.0,
                pf_enabled=True,
                pf_capped_15k=True,
                esi_enabled=False,
                professional_tax=0.0,
                tds_monthly=0.0,
            ),
        ]
        db.add_all(employees)
        db.flush()

        # Seed a few recent attendance logs for demonstration
        today = date.today()
        for offset in (1, 2):
            d = today - timedelta(days=offset)
            for idx, emp in enumerate(employees):
                ci = datetime.combine(d, datetime.strptime("09:28" if idx != 2 else "09:52", "%H:%M").time())
                co = datetime.combine(d, datetime.strptime("18:35", "%H:%M").time())
                db.add(
                    AttendanceLog(
                        employee_id=emp.id,
                        attendance_date=d,
                        check_in_time=ci,
                        check_out_time=co,
                        worked_hours=round((co - ci).total_seconds() / 3600.0, 2),
                        status="Late" if idx == 2 else "Present",
                        check_in_method="QR-WiFi",
                        client_ip="192.168.1.12",
                        wifi_verified=True,
                        wifi_ssid_matched=settings.office_wifi_ssid,
                        notes="Seeded office attendance log",
                    )
                )

    if db.query(AttendancePolicy).count() == 0:
        db.add(
            AttendancePolicy(
                name="Standard Office & Wi-Fi QR Attendance Policy",
                office_start_time="09:30",
                office_end_time="18:30",
                grace_minutes=15,
                half_day_hours=4.5,
                full_day_hours=8.0,
                working_days="Mon,Tue,Wed,Thu,Fri",
                monthly_paid_leaves=1.5,
                late_marks_for_half_day=3,
                policy_summary=(
                    "1. Standard shift is 09:30 AM to 06:30 PM (Monday to Friday).\n"
                    "2. Grace period is 15 minutes (until 09:45 AM); arrivals after 09:45 AM are marked Late.\n"
                    "3. Every 3 Late marks in a calendar month convert into a 0.5-day LOP deduction.\n"
                    "4. Minimum 8.0 hours required for Full Day; under 4.5 hours counts as Half-Day.\n"
                    "5. Employees receive 1.5 paid leaves per month.\n"
                    "6. QR Check-In/Check-Out requires connection to company Wi-Fi (maze 5g / maze 5)."
                ),
                is_active=True,
            )
        )

    if db.query(WifiConfig).count() == 0:
        lan_ip = get_local_lan_ip()
        subnets = settings.allowed_subnets
        if lan_ip and not lan_ip.startswith("127.") and "." in lan_ip:
            prefix = ".".join(lan_ip.split(".")[:3]) + ".0/24"
            if prefix not in subnets:
                subnets = f"{prefix},{subnets}"

        db.add(
            WifiConfig(
                ssid_name=settings.office_wifi_ssid,
                alias_name=settings.office_wifi_alias,
                allowed_subnets=subnets,
                allowed_public_ips=settings.allowed_public_ips,
                strict_mode=settings.strict_wifi_check,
                is_temporary=True,
                notes=(
                    f"Temporary Wi-Fi guard configured for '{settings.office_wifi_ssid}' "
                    f"(alias '{settings.office_wifi_alias}'). Employees connected to this Wi-Fi "
                    "can scan the live QR code to mark check-in and check-out."
                ),
            )
        )

    db.commit()

    if db.query(PayrollRun).count() == 0:
        current_month = date.today().strftime("%Y-%m")
        admin = db.query(Employee).filter(Employee.role == "admin").first()
        run_monthly_payroll(
            db=db,
            month=current_month,
            processed_by_id=admin.id if admin else None,
        )
