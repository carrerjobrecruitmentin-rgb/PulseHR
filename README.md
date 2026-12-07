# PulseHR — Python HRMS, QR Wi-Fi Attendance & Salary/PF Payroll

Full-stack **Human Resource Management System (HRMS)** built with **Python (FastAPI + SQLAlchemy)**, **React (Vite)**, **DBeaver-ready SQLite/PostgreSQL**, **SEO-optimized landing pages**, **QR Code + Company Wi-Fi (`maze 5g / maze 5`) Attendance**, and **Salary CTC & PF Deduction Calculation**.

---

## Features

1. **SEO-Optimized Website (`/`, `/robots.txt`, `/sitemap.xml`)**
   - Server-rendered semantic HTML5 landing page at `/` with `<title>`, `<meta name="description">`, canonical link, Open Graph, Twitter Card, and `JSON-LD` (`SoftwareApplication` + `FAQPage`) structured data.
   - Dynamic `robots.txt` and `sitemap.xml`.

2. **QR Code Attendance + Temporary Company Wi-Fi Guard (`maze 5g / maze 5`)**
   - Live rotating HMAC-signed QR code (`qrcode` + Pillow) that auto-refreshes every 90 seconds.
   - Mobile phones connected to **`maze 5g` / `maze 5`** can scan the QR code with their native camera or `/app/scan`.
   - Backend verifies both the cryptographic QR token and the caller's network IP/subnet (`192.168.1.0/24` locally, or bound Office Router Public IP when cloud-hosted).

3. **Configurable Attendance Policy**
   - Office start/end time (`09:30` – `18:30`), grace period (`15` mins), half-day & full-day hour thresholds, working days, monthly paid leave quota (`1.5`), and late-mark LOP conversion (`3 Lates = 0.5 day LOP`).

4. **Salary CTC & PF Deduction Engine**
   - Breaks down Annual CTC into **Basic Salary**, **Fixed Allowance**, **Employer PF (12%)**, and **Employee PF Deduction (12%, capped at ₹15,000 basic wage or uncapped)** with attendance-linked Loss of Pay (LOP).
   - Monthly payroll processor + printable Payslip modal + CSV export.

5. **DBeaver Database Support**
   - Uses **SQLite** (`data/hrms.db`) locally out of the box (no PostgreSQL installation required) and supports PostgreSQL via `DATABASE_URL` when hosted.
   - Reference SQL schema available in `db/schema.sql`.

---

## Step-by-Step Setup & Run Guide (Windows / Git Bash)

### Step 1: Install dependencies & build frontend
In Git Bash (`MINGW64`) or PowerShell inside the project folder:
```bash
pip install -r requirements.txt
cd frontend
npm install
npm run build
cd ..
```

### Step 2: Run the Python Server (creates `data/hrms.db` automatically!)
Use `python -m uvicorn` (instead of bare `uvicorn`, which fixes `bash: uvicorn: command not found` on Windows Git Bash):
```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```
Or simply run `./start.sh` in Git Bash (or double-click `run_server.bat` in Windows Explorer).

Once started, open:
- **SEO Home Page**: `http://localhost:8000/`
- **React HRMS Portal**: `http://localhost:8000/app`
- **Mobile Phones on `maze 5g`**: scan the QR code on `http://localhost:8000/app/attendance` (it encodes your PC's Wi-Fi LAN IP automatically, e.g. `http://192.168.1.12:8000/app/scan?token=...`).

---

## Step-by-Step DBeaver Database Setup (Fixes `Connection to localhost:5432 refused`)

> **Why `localhost:5432 refused` happened:** Port `5432` is PostgreSQL, which is only used if you install a PostgreSQL server or deploy to the cloud. Locally, PulseHR uses a **SQLite database file** (`data/hrms.db`)—no server or port `5432` needed!

1. **Start the website once** (`python -m uvicorn app.main:app --host 0.0.0.0 --port 8000`) so `data/hrms.db` is created and seeded.
2. Open **DBeaver**.
3. Click **Database** → **New Database Connection**.
4. Select **SQLite** (do **not** choose PostgreSQL). Click **Next**.
5. Click **Browse...** next to **Path** and select:
   `C:\Users\lenovo\Desktop\HR website\data\hrms.db`
6. Click **Test Connection** (DBeaver will prompt once to download the SQLite driver if needed — click **Download**).
7. Click **Finish**. Expand the connection in DBeaver's Database Navigator to view and query all tables:
   - `employees`
   - `attendance_policies`
   - `wifi_configs`
   - `attendance_logs`
   - `payroll_runs`
   - `payslips`

---

## Demo Accounts

| Role | Email | Password | Employee Code |
| :--- | :--- | :--- | :--- |
| Admin | `admin@pulsehr.local` | `Admin@123` | `EMP001` |
| HR Manager | `hr@pulsehr.local` | `Hr@12345` | `EMP002` |
| Employee | `aarav@pulsehr.local` | `Emp@1234` | `EMP003` |
