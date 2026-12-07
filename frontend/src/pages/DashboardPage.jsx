import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Calculator,
  CalendarCheck,
  Database,
  QrCode,
  ShieldCheck,
  Users,
  Wifi,
} from 'lucide-react';
import { apiRequest, formatINR } from '../api';

export default function DashboardPage({ user }) {
  const [dbInfo, setDbInfo] = useState(null);
  const [wifiInfo, setWifiInfo] = useState(null);
  const [policy, setPolicy] = useState(null);
  const [logs, setLogs] = useState([]);

  useEffect(() => {
    apiRequest('/api/system/db-info').then(setDbInfo).catch(() => {});
    apiRequest('/api/attendance/wifi-config').then(setWifiInfo).catch(() => {});
    apiRequest('/api/attendance/policy').then(setPolicy).catch(() => {});
    if (user) {
      apiRequest('/api/attendance/logs').then(setLogs).catch(() => {});
    }
  }, [user]);

  const liveWifi = wifiInfo?.live_check;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">
            {user ? `Welcome, ${user.full_name}` : 'PulseHR Command Center'}
          </h1>
          <p className="page-subtitle">
            Python FastAPI + React HRMS with QR Wi-Fi Attendance, Policy Enforcement &amp; CTC/PF Payroll
          </p>
        </div>
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          <Link to="/scan" className="btn btn-accent">
            <QrCode size={16} /> Mobile QR Scan
          </Link>
          <Link to="/attendance" className="btn btn-primary">
            <CalendarCheck size={16} /> Kiosk QR &amp; Policy
          </Link>
        </div>
      </div>

      <div className="grid-4" style={{ marginBottom: 22 }}>
        <div className="card">
          <div className="stat-label" style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <Users size={15} color="var(--primary)" /> Active Workforce
          </div>
          <div className="stat-value">{dbInfo?.counts?.employees ?? '—'}</div>
          <div style={{ fontSize: '0.8rem', color: 'var(--muted)', marginTop: 4 }}>
            Stored in {dbInfo?.engine || 'SQLite'}
          </div>
        </div>

        <div className="card">
          <div className="stat-label" style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <Wifi size={15} color="var(--accent)" /> Wi-Fi Guard ({wifiInfo?.config?.ssid_name || 'maze 5g'})
          </div>
          <div className="stat-value" style={{ fontSize: '1.25rem', marginTop: 10 }}>
            {liveWifi ? (
              liveWifi.verified ? (
                <span className="badge badge-success">Verified ({liveWifi.client_ip})</span>
              ) : (
                <span className="badge badge-danger">Outside Wi-Fi</span>
              )
            ) : (
              'Checking...'
            )}
          </div>
          <div style={{ fontSize: '0.8rem', color: 'var(--muted)', marginTop: 8 }}>
            Alias: {wifiInfo?.config?.alias_name || 'maze 5'} (Temporary)
          </div>
        </div>

        <div className="card">
          <div className="stat-label" style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <ShieldCheck size={15} color="var(--warn)" /> Shift &amp; Grace Policy
          </div>
          <div className="stat-value" style={{ fontSize: '1.35rem' }}>
            {policy ? `${policy.office_start_time} – ${policy.office_end_time}` : '09:30 – 18:30'}
          </div>
          <div style={{ fontSize: '0.8rem', color: 'var(--muted)', marginTop: 4 }}>
            {policy ? `${policy.grace_minutes} min grace · ${policy.full_day_hours}h full day` : ''}
          </div>
        </div>

        <div className="card">
          <div className="stat-label" style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <Database size={15} color="var(--primary)" /> Attendance &amp; Payslips
          </div>
          <div className="stat-value">
            {dbInfo?.counts?.attendance_logs ?? 0} / {dbInfo?.counts?.payslips ?? 0}
          </div>
          <div style={{ fontSize: '0.8rem', color: 'var(--muted)', marginTop: 4 }}>
            Logs / Generated Payslips
          </div>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-title">
            <Calculator size={18} color="var(--primary)" /> Quick Actions
          </div>
          <div style={{ display: 'grid', gap: 10 }}>
            <Link to="/attendance" className="btn btn-outline" style={{ justifyContent: 'flex-start' }}>
              <QrCode size={16} /> Display Rotating Office QR Code &amp; Edit Attendance Policy
            </Link>
            <Link to="/payroll" className="btn btn-outline" style={{ justifyContent: 'flex-start' }}>
              <Calculator size={16} /> Calculate CTC Breakdown, PF Deductions &amp; Run Monthly Payroll
            </Link>
            <Link to="/dbeaver" className="btn btn-outline" style={{ justifyContent: 'flex-start' }}>
              <Database size={16} /> View DBeaver SQLite / PostgreSQL Connection &amp; SEO Status
            </Link>
            {user && (
              <div className="alert alert-info" style={{ marginTop: 6, marginBottom: 0 }}>
                Your Configured Annual CTC: <strong>{formatINR(user.annual_ctc)}</strong> &middot; PF:{' '}
                <strong>{user.pf_enabled ? (user.pf_capped_15k ? '12% (₹15k Cap)' : '12% Actual') : 'Disabled'}</strong>
              </div>
            )}
          </div>
        </div>

        <div className="card">
          <div className="card-title">
            <CalendarCheck size={18} color="var(--accent)" /> Recent Attendance Activity
          </div>
          {!user ? (
            <div className="alert alert-info">
              <Link to="/login" style={{ textDecoration: 'underline', fontWeight: 700 }}>
                Sign in
              </Link>{' '}
              to view personal or organization-wide attendance logs, or open{' '}
              <Link to="/scan" style={{ textDecoration: 'underline', fontWeight: 700 }}>
                Scan Check-In
              </Link>{' '}
              directly with your employee code.
            </div>
          ) : logs.length === 0 ? (
            <p style={{ color: 'var(--muted)' }}>No attendance logs recorded yet.</p>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Employee</th>
                    <th>Date</th>
                    <th>Entry Time</th>
                    <th>Exit Time</th>
                    <th>Hours</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {logs.slice(0, 6).map((l) => (
                    <tr key={l.id}>
                      <td>{l.employee_name}</td>
                      <td>{l.attendance_date}</td>
                      <td>
                        {l.check_in_time
                          ? new Date(l.check_in_time).toLocaleTimeString([], {
                              hour: '2-digit',
                              minute: '2-digit',
                            })
                          : '—'}
                      </td>
                      <td>
                        {l.check_out_time
                          ? new Date(l.check_out_time).toLocaleTimeString([], {
                              hour: '2-digit',
                              minute: '2-digit',
                            })
                          : '—'}
                      </td>
                      <td>{l.worked_hours}h</td>
                      <td>
                        <span
                          className={`badge ${
                            l.status === 'Present'
                              ? 'badge-success'
                              : l.status === 'Late'
                              ? 'badge-warn'
                              : 'badge-info'
                          }`}
                        >
                          {l.status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
