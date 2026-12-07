# PulseHR — Python HRMS, QR Wi-Fi Attendance & CTC/PF Payroll

Full-stack **Human Resource Management System (HRMS)** built with **Python (FastAPI + SQLAlchemy)**, **React (Vite)**, **DBeaver-ready SQLite/PostgreSQL**, **SEO-optimized landing pages**, **QR Code + Company Wi-Fi (`maze 5g / maze 5`) Attendance**, and **CTC & PF Payroll Calculation**.

---

## Features

1. **SEO-Optimized Website (`/`, `/robots.txt`, `/sitemap.xml`)**
   - Server-rendered semantic HTML5 landing page at `/` with `<title>`, `<meta name="description">`, canonical link, Open Graph, Twitter Card, and `JSON-LD` (`SoftwareApplication` + `FAQPage`) structured data.
   - Dynamic `robots.txt` and `sitemap.xml`.
   - Interactive CTC & PF quick estimator right on the landing page.

2. **QR Code Attendance + Temporary Company Wi-Fi Guard (`maze 5g / maze 5`)**
   - Live rotating HMAC-signed QR code (`qrcode` + Pillow) that auto-refreshes every 90 seconds.
   - Mobile phones connected to **`maze 5g` / `maze 5`** can scan the QR code with their native camera or the built-in web camera scanner (`/app/scan`).
   - Backend verifies both the cryptographic QR token and the caller's network IP/subnet (`192.168.1.0/24` locally, or bound Office Router Public IP when cloud-hosted).
   - Employees outside the office Wi-Fi are blocked with a clear diagnostic message.

3. **Configurable Attendance Policy**
   - Office start/end time (`09:30` – `18:30`), grace period (`15` mins), half-day & full-day hour thresholds, working days, monthly paid leave quota (`1.5`), and late-mark LOP conversion (`3 Lates = 0.5 day LOP`).

4. **CTC Payroll & PF Deduction Engine**
   - Breaks down Annual CTC into Basic, HRA, Special Allowance, Employer PF (12%), Employee PF (12% capped at ₹15,000 wage ceiling or uncapped), ESI (optional), Professional Tax, TDS, and attendance-linked Loss of Pay (LOP).
   - Monthly payroll processor + printable Payslip modal + CSV export.

5. **DBeaver Database Support**
   - Uses SQLite (`data/hrms.db`) locally out of the box and supports PostgreSQL via `DATABASE_URL`.
   - Reference SQL schema available in `db/schema.sql`.

---

## Demo Accounts

| Role | Email | Password | Employee Code |
| :--- | :--- | :--- | :--- |
| Admin | `admin@pulsehr.local` | `Admin@123` | `EMP001` |
| HR Manager | `hr@pulsehr.local` | `Hr@12345` | `EMP002` |
| Employee | `aarav@pulsehr.local` | `Emp@1234` | `EMP003` |

---

## Quick Start (Local Windows / Mac / Linux)

### 1. Install Python dependencies
```bash
pip install -r requirements.txt
```

### 2. Build the React frontend
```bash
cd frontend
npm install
npm run build
cd ..
```

### 3. Start the Python FastAPI server (accessible on your `maze 5g` Wi-Fi LAN!)
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```
- SEO Home Page: `http://localhost:8000/`
- React HRMS Portal: `http://localhost:8000/app`
- Mobile Phones on `maze 5g`: scan the QR code on `/app/attendance` (it automatically encodes your machine's LAN IP, e.g. `http://192.168.1.12:8000/app/scan?token=...`).

---

## Connecting DBeaver

1. Start the server once so `data/hrms.db` is created.
2. Open **DBeaver** → **Database** → **New Database Connection** → select **SQLite**.
3. Browse to `<project-folder>/data/hrms.db` and click **Finish**.
4. Inspect tables: `employees`, `attendance_policies`, `wifi_configs`, `attendance_logs`, `payroll_runs`, `payslips`.
   - For PostgreSQL in production, set `DATABASE_URL=postgresql+psycopg2://user:pass@host:5432/dbname` and connect DBeaver using the PostgreSQL driver.

---

## Uploading to GitHub & Hosting

### Push to GitHub
```bash
git init
git add .
git commit -m "Initial commit: PulseHR Python HRMS with QR Wi-Fi attendance & CTC/PF payroll"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```

### Host on Render (1-Click with `render.yaml` & `Dockerfile`)
1. Push the repository to GitHub.
2. Go to [Render Dashboard](https://dashboard.render.com/) → **New +** → **Blueprint** → select your GitHub repo.
3. Render reads `render.yaml`, builds the `Dockerfile` (React + FastAPI), provisions PostgreSQL (`pulsehr-db`), and deploys your live HTTPS URL.
4. Once live, sign in as Admin on **QR & Attendance Policy**, connect your phone/laptop to `maze 5g`, and click **Bind Current IP** so cloud requests from `maze 5g` are verified automatically.
