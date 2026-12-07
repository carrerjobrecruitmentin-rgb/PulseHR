import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  CheckCircle2,
  ClipboardList,
  Clock,
  Download,
  QrCode,
  RefreshCw,
  Save,
  ShieldAlert,
  Wifi,
} from 'lucide-react';
import { apiRequest } from '../api';

export default function AttendancePage({ user }) {
  const isAdminOrHr = user?.role === 'admin' || user?.role === 'hr';

  const [qrData, setQrData] = useState(null);
  const [countdown, setCountdown] = useState(0);
  const [policy, setPolicy] = useState(null);
  const [wifiState, setWifiState] = useState(null);
  const [logs, setLogs] = useState([]);
  const [employeesList, setEmployeesList] = useState([]);
  const [filterDate, setFilterDate] = useState('');
  const [filterMonth, setFilterMonth] = useState('');
  const [filterEmployeeId, setFilterEmployeeId] = useState('');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  const loadLogs = useCallback(async () => {
    if (!user) return;
    try {
      const params = new URLSearchParams();
      if (filterDate) params.set('attendance_date', filterDate);
      if (filterMonth) params.set('month', filterMonth);
      if (isAdminOrHr && filterEmployeeId) params.set('employee_id', filterEmployeeId);
      const qs = params.toString();
      const logRows = await apiRequest(`/api/attendance/logs${qs ? `?${qs}` : ''}`);
      setLogs(logRows);
    } catch (err) {
      setError(err.message);
    }
  }, [user, isAdminOrHr, filterDate, filterMonth, filterEmployeeId]);

  const loadQr = useCallback(async () => {
    try {
      const data = await apiRequest('/api/attendance/qr');
      setQrData(data);
      setCountdown(data.ttl_seconds || 90);
    } catch (err) {
      setError(err.message);
    }
  }, []);

  const loadAll = useCallback(async () => {
    try {
      const [pol, wifi] = await Promise.all([
        apiRequest('/api/attendance/policy'),
        apiRequest('/api/attendance/wifi-config'),
      ]);
      setPolicy(pol);
      setWifiState(wifi);
      if (isAdminOrHr) {
        const emps = await apiRequest('/api/employees');
        setEmployeesList(emps);
      }
    } catch (err) {
      setError(err.message);
    }
  }, [isAdminOrHr]);

  useEffect(() => {
    loadQr();
    loadAll();
  }, [loadQr, loadAll]);

  useEffect(() => {
    loadLogs();
  }, [loadLogs]);

  function exportAttendanceCsv() {
    if (!logs.length) return;
    const headers = [
      'Date',
      'Employee Code',
      'Employee Name',
      'Department',
      'Entry Time',
      'Exit Time',
      'Worked Hours',
      'Status',
      'Method',
      'Wi-Fi SSID',
    ];
    const rows = logs.map((l) => [
      l.attendance_date,
      l.employee_code,
      `"${l.employee_name}"`,
      `"${l.department}"`,
      l.check_in_time ? new Date(l.check_in_time).toLocaleTimeString() : '',
      l.check_out_time ? new Date(l.check_out_time).toLocaleTimeString() : '',
      l.worked_hours,
      l.status,
      l.check_in_method,
      l.wifi_ssid_matched || '',
    ]);
    const csv = [headers.join(','), ...rows.map((r) => r.join(','))].join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `attendance-entry-exit-${filterDate || filterMonth || 'all'}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }

  useEffect(() => {
    if (!countdown) return undefined;
    const timer = setInterval(() => {
      setCountdown((prev) => {
        if (prev <= 1) {
          loadQr();
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(timer);
  }, [countdown, loadQr]);

  async function savePolicy(e) {
    e.preventDefault();
    setMessage('');
    setError('');
    try {
      const updated = await apiRequest('/api/attendance/policy', {
        method: 'PUT',
        body: JSON.stringify(policy),
      });
      setPolicy(updated);
      setMessage('Attendance policy updated successfully.');
    } catch (err) {
      setError(err.message);
    }
  }

  async function saveWifi(e) {
    e.preventDefault();
    setMessage('');
    setError('');
    try {
      await apiRequest('/api/attendance/wifi-config', {
        method: 'PUT',
        body: JSON.stringify(wifiState.config),
      });
      await loadAll();
      await loadQr();
      setMessage('Company Wi-Fi guard updated successfully.');
    } catch (err) {
      setError(err.message);
    }
  }

  async function bindCurrentIp() {
    setMessage('');
    setError('');
    try {
      const res = await apiRequest('/api/attendance/wifi-config/bind-current-ip', {
        method: 'POST',
      });
      setMessage(res.message);
      await loadAll();
    } catch (err) {
      setError(err.message);
    }
  }

  const liveWifi = wifiState?.live_check;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">QR Attendance Kiosk, Wi-Fi Guard &amp; Policy</h1>
          <p className="page-subtitle">
            Scan the rotating QR code while connected to company Wi-Fi (<strong>{wifiState?.config?.ssid_name || 'maze 5g'}</strong> / <strong>{wifiState?.config?.alias_name || 'maze 5'}</strong>).
          </p>
        </div>
        <Link to="/scan" className="btn btn-accent">
          <QrCode size={16} /> Open Mobile Camera Scanner
        </Link>
      </div>

      {message && <div className="alert alert-success">{message}</div>}
      {error && <div className="alert alert-error">{error}</div>}

      <div className="grid-2" style={{ marginBottom: 22 }}>
        {/* Live QR Kiosk */}
        <div className="card" style={{ textAlign: 'center' }}>
          <div className="card-title" style={{ justifyContent: 'center' }}>
            <QrCode size={19} color="var(--primary)" /> Live Office Entry QR Code
          </div>
          {qrData ? (
            <>
              <div className="qr-box" style={{ margin: '10px auto 14px' }}>
                <img
                  src={qrData.qr_image_base64}
                  alt="Company Attendance QR Code"
                  style={{ width: 220, height: 220, display: 'block' }}
                />
              </div>
              <div style={{ marginBottom: 10 }}>
                <span className="badge badge-info" style={{ marginRight: 8 }}>
                  Refreshes in {countdown}s
                </span>
                <span className="badge badge-success">
                  Wi-Fi Required: {qrData.wifi_ssid} ({qrData.wifi_alias})
                </span>
              </div>
              <p
                style={{
                  color: 'var(--muted)',
                  fontSize: '0.82rem',
                  wordBreak: 'break-all',
                  marginBottom: 12,
                }}
              >
                Scan URL: <a href={qrData.scan_url} style={{ color: 'var(--primary)' }}>{qrData.scan_url}</a>
              </p>
              <button className="btn btn-outline" onClick={loadQr}>
                <RefreshCw size={15} /> Regenerate QR Now
              </button>
            </>
          ) : (
            <p style={{ color: 'var(--muted)' }}>Loading live QR code...</p>
          )}
        </div>

        {/* Wi-Fi Guard Configuration */}
        <div className="card">
          <div className="card-title">
            <Wifi size={19} color="var(--accent)" /> Temporary Wi-Fi Verification ({wifiState?.config?.ssid_name || 'maze 5g'})
          </div>
          {liveWifi && (
            <div className={`alert ${liveWifi.verified ? 'alert-success' : 'alert-error'}`}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontWeight: 700 }}>
                {liveWifi.verified ? <CheckCircle2 size={17} /> : <ShieldAlert size={17} />}
                {liveWifi.verified ? 'Current Device Passes Wi-Fi Check' : 'Current Device Blocked'}
              </div>
              <div style={{ fontSize: '0.85rem', marginTop: 4 }}>
                Your IP: <strong>{liveWifi.client_ip}</strong> &middot; {liveWifi.reason}
              </div>
            </div>
          )}

          {wifiState?.config && (
            <form onSubmit={saveWifi} style={{ display: 'grid', gap: 12 }}>
              <div className="form-grid">
                <div className="field">
                  <label>Primary Wi-Fi SSID</label>
                  <input
                    value={wifiState.config.ssid_name}
                    disabled={!isAdminOrHr}
                    onChange={(e) =>
                      setWifiState({
                        ...wifiState,
                        config: { ...wifiState.config, ssid_name: e.target.value },
                      })
                    }
                  />
                </div>
                <div className="field">
                  <label>Wi-Fi Alias / Display Name</label>
                  <input
                    value={wifiState.config.alias_name}
                    disabled={!isAdminOrHr}
                    onChange={(e) =>
                      setWifiState({
                        ...wifiState,
                        config: { ...wifiState.config, alias_name: e.target.value },
                      })
                    }
                  />
                </div>
              </div>

              <div className="field">
                <label>Allowed LAN Subnets (CIDR, comma-separated)</label>
                <input
                  value={wifiState.config.allowed_subnets}
                  disabled={!isAdminOrHr}
                  onChange={(e) =>
                    setWifiState({
                      ...wifiState,
                      config: { ...wifiState.config, allowed_subnets: e.target.value },
                    })
                  }
                />
              </div>

              <div className="field">
                <label>Allowed Office Public IPs (for Cloud Hosting on Render/Railway)</label>
                <input
                  value={wifiState.config.allowed_public_ips}
                  placeholder="Click 'Bind Current Office IP' when on maze 5g"
                  disabled={!isAdminOrHr}
                  onChange={(e) =>
                    setWifiState({
                      ...wifiState,
                      config: { ...wifiState.config, allowed_public_ips: e.target.value },
                    })
                  }
                />
              </div>

              <label className="checkbox-row">
                <input
                  type="checkbox"
                  checked={wifiState.config.strict_mode}
                  disabled={!isAdminOrHr}
                  onChange={(e) =>
                    setWifiState({
                      ...wifiState,
                      config: { ...wifiState.config, strict_mode: e.target.checked },
                    })
                  }
                />
                <span>Strict Mode: Block QR scan if mobile is NOT on company Wi-Fi</span>
              </label>

              {isAdminOrHr ? (
                <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', marginTop: 4 }}>
                  <button type="submit" className="btn btn-primary">
                    <Save size={15} /> Save Wi-Fi Policy
                  </button>
                  <button type="button" className="btn btn-outline" onClick={bindCurrentIp}>
                    <Wifi size={15} /> Bind Current IP ({liveWifi?.client_ip})
                  </button>
                </div>
              ) : (
                <p style={{ color: 'var(--muted)', fontSize: '0.82rem' }}>
                  Sign in as Admin/HR to edit Wi-Fi guard settings.
                </p>
              )}
            </form>
          )}
        </div>
      </div>

      {/* Attendance Policy */}
      <div className="card" style={{ marginBottom: 22 }}>
        <div className="card-title">
          <ClipboardList size={19} color="var(--warn)" /> Company Attendance Policy
        </div>
        {policy && (
          <form onSubmit={savePolicy} style={{ display: 'grid', gap: 14 }}>
            <div className="form-grid">
              <div className="field">
                <label>Office Start Time</label>
                <input
                  type="time"
                  value={policy.office_start_time}
                  disabled={!isAdminOrHr}
                  onChange={(e) => setPolicy({ ...policy, office_start_time: e.target.value })}
                />
              </div>
              <div className="field">
                <label>Office End Time</label>
                <input
                  type="time"
                  value={policy.office_end_time}
                  disabled={!isAdminOrHr}
                  onChange={(e) => setPolicy({ ...policy, office_end_time: e.target.value })}
                />
              </div>
              <div className="field">
                <label>Grace Period (Minutes)</label>
                <input
                  type="number"
                  value={policy.grace_minutes}
                  disabled={!isAdminOrHr}
                  onChange={(e) => setPolicy({ ...policy, grace_minutes: Number(e.target.value) })}
                />
              </div>
              <div className="field">
                <label>Half-Day Min Hours</label>
                <input
                  type="number"
                  step="0.5"
                  value={policy.half_day_hours}
                  disabled={!isAdminOrHr}
                  onChange={(e) => setPolicy({ ...policy, half_day_hours: Number(e.target.value) })}
                />
              </div>
              <div className="field">
                <label>Full-Day Min Hours</label>
                <input
                  type="number"
                  step="0.5"
                  value={policy.full_day_hours}
                  disabled={!isAdminOrHr}
                  onChange={(e) => setPolicy({ ...policy, full_day_hours: Number(e.target.value) })}
                />
              </div>
              <div className="field">
                <label>Monthly Paid Leaves</label>
                <input
                  type="number"
                  step="0.5"
                  value={policy.monthly_paid_leaves}
                  disabled={!isAdminOrHr}
                  onChange={(e) =>
                    setPolicy({ ...policy, monthly_paid_leaves: Number(e.target.value) })
                  }
                />
              </div>
              <div className="field">
                <label>Late Marks = 0.5 Day LOP</label>
                <input
                  type="number"
                  value={policy.late_marks_for_half_day}
                  disabled={!isAdminOrHr}
                  onChange={(e) =>
                    setPolicy({ ...policy, late_marks_for_half_day: Number(e.target.value) })
                  }
                />
              </div>
              <div className="field">
                <label>Working Days</label>
                <input
                  value={policy.working_days}
                  disabled={!isAdminOrHr}
                  onChange={(e) => setPolicy({ ...policy, working_days: e.target.value })}
                />
              </div>
            </div>

            <div className="field">
              <label>Policy Rules Summary</label>
              <textarea
                rows={4}
                value={policy.policy_summary}
                disabled={!isAdminOrHr}
                onChange={(e) => setPolicy({ ...policy, policy_summary: e.target.value })}
              />
            </div>

            {isAdminOrHr && (
              <div>
                <button type="submit" className="btn btn-primary">
                  <Save size={15} /> Save Attendance Policy
                </button>
              </div>
            )}
          </form>
        )}
      </div>

      {/* Date-Wise Entry & Exit Attendance Logs */}
      <div className="card">
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            flexWrap: 'wrap',
            gap: 12,
            marginBottom: 16,
          }}
        >
          <div className="card-title" style={{ marginBottom: 0 }}>
            <Clock size={18} color="var(--primary)" /> Date-Wise Entry &amp; Exit Time Register
          </div>

          {user && (
            <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center' }}>
              <input
                type="date"
                value={filterDate}
                title="Filter by specific date"
                onChange={(e) => {
                  setFilterDate(e.target.value);
                  if (e.target.value) setFilterMonth('');
                }}
                style={{
                  padding: '7px 10px',
                  borderRadius: 8,
                  border: '1px solid var(--border)',
                  background: 'var(--bg)',
                  color: 'var(--text)',
                }}
              />
              <input
                type="month"
                value={filterMonth}
                title="Filter by month"
                onChange={(e) => {
                  setFilterMonth(e.target.value);
                  if (e.target.value) setFilterDate('');
                }}
                style={{
                  padding: '7px 10px',
                  borderRadius: 8,
                  border: '1px solid var(--border)',
                  background: 'var(--bg)',
                  color: 'var(--text)',
                }}
              />
              {isAdminOrHr && (
                <select
                  value={filterEmployeeId}
                  onChange={(e) => setFilterEmployeeId(e.target.value)}
                  style={{
                    padding: '7px 10px',
                    borderRadius: 8,
                    border: '1px solid var(--border)',
                    background: 'var(--bg)',
                    color: 'var(--text)',
                  }}
                >
                  <option value="">All Employees</option>
                  {employeesList.map((emp) => (
                    <option key={emp.id} value={emp.id}>
                      {emp.employee_code} — {emp.full_name}
                    </option>
                  ))}
                </select>
              )}
              {(filterDate || filterMonth || filterEmployeeId) && (
                <button
                  type="button"
                  className="btn btn-outline"
                  onClick={() => {
                    setFilterDate('');
                    setFilterMonth('');
                    setFilterEmployeeId('');
                  }}
                >
                  Clear
                </button>
              )}
              {logs.length > 0 && (
                <button
                  type="button"
                  className="btn btn-outline"
                  onClick={exportAttendanceCsv}
                >
                  <Download size={14} /> Export CSV
                </button>
              )}
            </div>
          )}
        </div>

        {!user ? (
          <div className="alert alert-info">
            <Link to="/login" style={{ textDecoration: 'underline', fontWeight: 700 }}>
              Sign in
            </Link>{' '}
            to view date-wise Entry &amp; Exit times.
          </div>
        ) : logs.length === 0 ? (
          <p style={{ color: 'var(--muted)' }}>No attendance records found for the selected filter.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Code</th>
                  <th>Employee</th>
                  <th>Entry Time</th>
                  <th>Exit Time</th>
                  <th>Worked Hours</th>
                  <th>Status</th>
                  <th>Wi-Fi Check</th>
                  <th>Client IP</th>
                </tr>
              </thead>
              <tbody>
                {logs.map((l) => (
                  <tr key={l.id}>
                    <td>
                      <strong>{l.attendance_date}</strong>
                    </td>
                    <td>{l.employee_code}</td>
                    <td>{l.employee_name}</td>
                    <td>
                      {l.check_in_time
                        ? new Date(l.check_in_time).toLocaleTimeString([], {
                            hour: '2-digit',
                            minute: '2-digit',
                            second: '2-digit',
                          })
                        : '—'}
                    </td>
                    <td>
                      {l.check_out_time
                        ? new Date(l.check_out_time).toLocaleTimeString([], {
                            hour: '2-digit',
                            minute: '2-digit',
                            second: '2-digit',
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
                    <td>
                      {l.wifi_verified ? (
                        <span className="badge badge-success">{l.wifi_ssid_matched || 'Verified'}</span>
                      ) : (
                        <span className="badge badge-info">{l.check_in_method}</span>
                      )}
                    </td>
                    <td>{l.client_ip || '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
