import os
import tempfile
from fastapi.testclient import TestClient

# Use an isolated temp SQLite database for automated tests
_tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db.close()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db.name}"

from app.main import app  # noqa: E402


def test_seo_endpoints():
    with TestClient(app) as client:
        res_home = client.get("/")
        assert res_home.status_code == 200
        assert '<meta name="description"' in res_home.text
        assert "application/ld+json" in res_home.text
        assert "maze 5g" in res_home.text

        res_robots = client.get("/robots.txt")
        assert res_robots.status_code == 200
        assert "Sitemap:" in res_robots.text

        res_sitemap = client.get("/sitemap.xml")
        assert res_sitemap.status_code == 200
        assert "<urlset" in res_sitemap.text


def test_ctc_and_pf_calculation():
    with TestClient(app) as client:
        res = client.post(
            "/api/payroll/calculate-ctc",
            json={
                "annual_ctc": 600000,
                "basic_pct": 50,
                "pf_enabled": True,
                "pf_capped_15k": True,
                "working_days": 22,
                "paid_days": 22,
            },
        )
        assert res.status_code == 200
        data = res.json()
        assert data["monthly_ctc"] == 50000.0
        assert data["basic_monthly"] == 25000.0
        assert data["hra_monthly"] == 0.0
        assert data["pf_employee"] == 1800.0
        assert data["pf_employer"] == 1800.0
        assert data["gross_earned"] == 48200.0
        assert data["net_pay"] == 46400.0


def test_qr_wifi_attendance_and_payroll_flow():
    with TestClient(app) as client:
        # 1. Login as Admin
        login_res = client.post(
            "/api/auth/login",
            json={"email": "admin@pulsehr.local", "password": "Admin@123"},
        )
        assert login_res.status_code == 200
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 2. Fetch live QR token
        qr_res = client.get("/api/attendance/qr")
        assert qr_res.status_code == 200
        qr_data = qr_res.json()
        assert qr_data["wifi_ssid"] == "maze 5g"
        assert qr_data["qr_image_base64"].startswith("data:image/png;base64,")

        # 3. Scan from outside public IP (e.g. mobile data) -> must be blocked 403
        blocked_res = client.post(
            "/api/attendance/scan",
            json={"token": qr_data["token"], "employee_code": "EMP003", "action": "check_in"},
            headers={"X-Forwarded-For": "49.36.120.45"},
        )
        assert blocked_res.status_code == 403

        # 4. Scan from maze 5g office LAN subnet -> must succeed 200
        ok_res = client.post(
            "/api/attendance/scan",
            json={"token": qr_data["token"], "employee_code": "EMP003", "action": "check_in"},
            headers={"X-Forwarded-For": "192.168.1.55"},
        )
        assert ok_res.status_code == 200
        assert ok_res.json()["status"] == "checked_in"
        assert ok_res.json()["log"]["wifi_ssid_matched"] == "maze 5g"

        # 5. Create new employee and update their payroll CTC & PF settings
        create_res = client.post(
            "/api/employees",
            json={
                "employee_code": "EMP099",
                "full_name": "Test Engineer",
                "email": "emp099@pulsehr.local",
                "annual_ctc": 600000,
                "basic_pct": 50,
                "pf_enabled": True,
                "pf_capped_15k": True,
            },
            headers=headers,
        )
        assert create_res.status_code == 201
        emp_id = create_res.json()["id"]

        update_res = client.put(
            f"/api/employees/{emp_id}",
            json={"annual_ctc": 900000, "basic_pct": 60, "pf_capped_15k": False},
            headers=headers,
        )
        assert update_res.status_code == 200
        assert update_res.json()["annual_ctc"] == 900000.0
        assert update_res.json()["basic_pct"] == 60.0
        assert update_res.json()["pf_capped_15k"] is False

        # 6. Run monthly payroll
        pay_res = client.post(
            "/api/payroll/run",
            json={"month": "2026-12"},
            headers=headers,
        )
        assert pay_res.status_code == 200
        pay_data = pay_res.json()
        assert len(pay_data["payslips"]) >= 5
        assert pay_data["run"]["total_pf_employee"] > 0

        # 7. Employee logs in, views date-wise attendance & downloads their own PDF payslip
        emp_login = client.post(
            "/api/auth/login",
            json={"email": "aarav@pulsehr.local", "password": "Emp@1234"},
        )
        assert emp_login.status_code == 200
        emp_headers = {"Authorization": f"Bearer {emp_login.json()['access_token']}"}

        emp_logs = client.get("/api/attendance/logs", headers=emp_headers)
        assert emp_logs.status_code == 200
        assert len(emp_logs.json()) >= 1

        emp_payslips = client.get("/api/payroll/payslips", headers=emp_headers)
        assert emp_payslips.status_code == 200
        slips = emp_payslips.json()
        assert len(slips) >= 1
        slip_id = slips[0]["id"]

        pdf_res = client.get(f"/api/payroll/payslips/{slip_id}/download", headers=emp_headers)
        assert pdf_res.status_code == 200
        assert pdf_res.headers["content-type"] == "application/pdf"
        assert pdf_res.content.startswith(b"%PDF")
