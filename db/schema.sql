-- PulseHR HRMS Database Schema (SQLite & PostgreSQL compatible reference for DBeaver)
-- Default local database file: ./data/hrms.db

CREATE TABLE IF NOT EXISTS employees (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    employee_code VARCHAR(32) NOT NULL UNIQUE,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(160) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'employee', -- admin | hr | employee
    department VARCHAR(80) NOT NULL DEFAULT 'Engineering',
    designation VARCHAR(80) NOT NULL DEFAULT 'Software Engineer',
    joining_date DATE NOT NULL,
    annual_ctc NUMERIC(12, 2) NOT NULL DEFAULT 600000.00,
    basic_pct NUMERIC(5, 2) NOT NULL DEFAULT 40.00,
    hra_pct NUMERIC(5, 2) NOT NULL DEFAULT 50.00,
    pf_enabled BOOLEAN NOT NULL DEFAULT 1,
    pf_capped_15k BOOLEAN NOT NULL DEFAULT 1,
    esi_enabled BOOLEAN NOT NULL DEFAULT 0,
    professional_tax NUMERIC(10, 2) NOT NULL DEFAULT 200.00,
    tds_monthly NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
    is_active BOOLEAN NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS attendance_policies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(120) NOT NULL DEFAULT 'Standard Office Attendance Policy',
    office_start_time VARCHAR(5) NOT NULL DEFAULT '09:30',
    office_end_time VARCHAR(5) NOT NULL DEFAULT '18:30',
    grace_minutes INTEGER NOT NULL DEFAULT 15,
    half_day_hours NUMERIC(4, 2) NOT NULL DEFAULT 4.50,
    full_day_hours NUMERIC(4, 2) NOT NULL DEFAULT 8.00,
    working_days VARCHAR(64) NOT NULL DEFAULT 'Mon,Tue,Wed,Thu,Fri',
    monthly_paid_leaves NUMERIC(4, 2) NOT NULL DEFAULT 1.50,
    late_marks_for_half_day INTEGER NOT NULL DEFAULT 3,
    policy_summary TEXT NOT NULL DEFAULT '',
    is_active BOOLEAN NOT NULL DEFAULT 1,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS wifi_configs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ssid_name VARCHAR(100) NOT NULL DEFAULT 'maze 5g',
    alias_name VARCHAR(100) NOT NULL DEFAULT 'maze 5',
    allowed_subnets TEXT NOT NULL DEFAULT '192.168.1.0/24,127.0.0.1/32,::1/128',
    allowed_public_ips TEXT NOT NULL DEFAULT '',
    strict_mode BOOLEAN NOT NULL DEFAULT 1,
    is_temporary BOOLEAN NOT NULL DEFAULT 1,
    notes TEXT NOT NULL DEFAULT 'Temporary Wi-Fi attendance guard bound to office router maze 5g / maze 5.',
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS attendance_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    employee_id INTEGER NOT NULL REFERENCES employees(id),
    attendance_date DATE NOT NULL,
    check_in_time TIMESTAMP,
    check_out_time TIMESTAMP,
    worked_hours NUMERIC(5, 2) NOT NULL DEFAULT 0.00,
    status VARCHAR(24) NOT NULL DEFAULT 'Present', -- Present | Late | Half-Day | Absent | On-Leave
    check_in_method VARCHAR(32) NOT NULL DEFAULT 'QR-WiFi',
    client_ip VARCHAR(64) NOT NULL DEFAULT '',
    wifi_verified BOOLEAN NOT NULL DEFAULT 0,
    wifi_ssid_matched VARCHAR(100) NOT NULL DEFAULT '',
    qr_token_id VARCHAR(64) NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(employee_id, attendance_date)
);

CREATE TABLE IF NOT EXISTS payroll_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    month VARCHAR(7) NOT NULL UNIQUE, -- YYYY-MM
    total_working_days INTEGER NOT NULL,
    processed_by_id INTEGER REFERENCES employees(id),
    total_gross NUMERIC(14, 2) NOT NULL DEFAULT 0.00,
    total_pf_employee NUMERIC(14, 2) NOT NULL DEFAULT 0.00,
    total_pf_employer NUMERIC(14, 2) NOT NULL DEFAULT 0.00,
    total_deductions NUMERIC(14, 2) NOT NULL DEFAULT 0.00,
    total_net_pay NUMERIC(14, 2) NOT NULL DEFAULT 0.00,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS payslips (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    payroll_run_id INTEGER NOT NULL REFERENCES payroll_runs(id),
    employee_id INTEGER NOT NULL REFERENCES employees(id),
    month VARCHAR(7) NOT NULL,
    working_days INTEGER NOT NULL,
    present_days NUMERIC(5, 2) NOT NULL,
    late_days INTEGER NOT NULL DEFAULT 0,
    half_days INTEGER NOT NULL DEFAULT 0,
    lop_days NUMERIC(5, 2) NOT NULL DEFAULT 0.00,
    paid_days NUMERIC(5, 2) NOT NULL,
    annual_ctc NUMERIC(12, 2) NOT NULL,
    monthly_ctc NUMERIC(12, 2) NOT NULL,
    basic_pay NUMERIC(12, 2) NOT NULL,
    hra_pay NUMERIC(12, 2) NOT NULL,
    special_allowance NUMERIC(12, 2) NOT NULL,
    gross_earned NUMERIC(12, 2) NOT NULL,
    pf_employee NUMERIC(12, 2) NOT NULL,
    pf_employer NUMERIC(12, 2) NOT NULL,
    esi_employee NUMERIC(12, 2) NOT NULL DEFAULT 0.00,
    esi_employer NUMERIC(12, 2) NOT NULL DEFAULT 0.00,
    professional_tax NUMERIC(12, 2) NOT NULL DEFAULT 0.00,
    tds NUMERIC(12, 2) NOT NULL DEFAULT 0.00,
    lop_deduction NUMERIC(12, 2) NOT NULL DEFAULT 0.00,
    total_deductions NUMERIC(12, 2) NOT NULL,
    net_pay NUMERIC(12, 2) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(employee_id, month)
);
