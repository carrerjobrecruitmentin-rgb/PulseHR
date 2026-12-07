import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { Camera, CheckCircle2, QrCode, ShieldAlert, Wifi } from 'lucide-react';
import { apiRequest } from '../api';
import QrScannerModal from '../components/QrScannerModal';

export default function ScanCheckinPage({ user }) {
  const [searchParams] = useSearchParams();
  const [token, setToken] = useState(searchParams.get('token') || '');
  const [employeeCode, setEmployeeCode] = useState(user?.employee_code || 'EMP003');
  const [directory, setDirectory] = useState([]);
  const [wifiState, setWifiState] = useState(null);
  const [showCamera, setShowCamera] = useState(false);
  const [action, setAction] = useState('auto');
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    const urlToken = searchParams.get('token');
    if (urlToken) setToken(urlToken);
  }, [searchParams]);

  useEffect(() => {
    if (user?.employee_code) setEmployeeCode(user.employee_code);
  }, [user]);

  useEffect(() => {
    apiRequest('/api/attendance/wifi-config').then(setWifiState).catch(() => {});
    apiRequest('/api/employees/public-directory').then(setDirectory).catch(() => {});
  }, []);

  function handleCameraDetected(decoded) {
    setShowCamera(false);
    try {
      const parsed = new URL(decoded);
      const t = parsed.searchParams.get('token');
      if (t) {
        setToken(t);
        return;
      }
    } catch {
      // Not a URL; treat as raw token
    }
    setToken(decoded);
  }

  async function fetchActiveTokenForDemo() {
    setError('');
    try {
      const qr = await apiRequest('/api/attendance/qr');
      setToken(qr.token);
    } catch (err) {
      setError(err.message);
    }
  }

  async function submitScan(e) {
    e.preventDefault();
    setError('');
    setResult(null);
    if (!token.trim()) {
      setError('Please scan the company QR code first using your camera.');
      return;
    }
    setSubmitting(true);
    try {
      const res = await apiRequest('/api/attendance/scan', {
        method: 'POST',
        body: JSON.stringify({
          token: token.trim(),
          employee_code: !user || user.role === 'admin' || user.role === 'hr' ? employeeCode : undefined,
          action,
        }),
      });
      setResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  const liveWifi = wifiState?.live_check;

  return (
    <div style={{ maxWidth: 560, margin: '10px auto' }}>
      <div className="card">
        <div className="card-title">
          <QrCode size={20} color="var(--primary)" /> Mobile QR Attendance Check-In
        </div>
        <p style={{ color: 'var(--muted)', fontSize: '0.9rem', marginBottom: 16 }}>
          Only employees connected to company Wi-Fi (<strong>{wifiState?.config?.ssid_name || 'maze 5g'}</strong> /{' '}
          <strong>{wifiState?.config?.alias_name || 'maze 5'}</strong>) can scan and mark attendance.
        </p>

        {liveWifi && (
          <div className={`alert ${liveWifi.verified ? 'alert-success' : 'alert-error'}`}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontWeight: 700 }}>
              {liveWifi.verified ? <Wifi size={17} /> : <ShieldAlert size={17} />}
              {liveWifi.verified
                ? `Connected to ${liveWifi.ssid_name} (${liveWifi.client_ip})`
                : `Not on ${liveWifi.ssid_name} (${liveWifi.client_ip})`}
            </div>
            <div style={{ fontSize: '0.84rem', marginTop: 4 }}>{liveWifi.reason}</div>
            {!liveWifi.verified && (
              <div style={{ fontSize: '0.82rem', marginTop: 6 }}>
                Admin: <Link to="/login" style={{ textDecoration: 'underline', fontWeight: 700 }}>Sign in</Link>{' '}
                and open <Link to="/attendance" style={{ textDecoration: 'underline', fontWeight: 700 }}>QR &amp; Attendance Policy</Link>{' '}
                to click <strong>Bind Current IP ({liveWifi.client_ip})</strong>.
              </div>
            )}
          </div>
        )}

        {result && (
          <div className="alert alert-success">
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontWeight: 700 }}>
              <CheckCircle2 size={18} /> {result.message}
            </div>
            {result.log && (
              <div style={{ fontSize: '0.84rem', marginTop: 6 }}>
                Date: {result.log.attendance_date} &middot; Status: <strong>{result.log.status}</strong>{' '}
                &middot; Wi-Fi: <strong>{result.log.wifi_ssid_matched}</strong>
              </div>
            )}
          </div>
        )}

        {error && <div className="alert alert-error">{error}</div>}

        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', marginBottom: 16 }}>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => setShowCamera(true)}
          >
            <Camera size={16} /> Open Camera QR Scanner
          </button>
          <button
            type="button"
            className="btn btn-outline"
            onClick={fetchActiveTokenForDemo}
          >
            Load Active Kiosk Token
          </button>
        </div>

        <form onSubmit={submitScan} style={{ display: 'grid', gap: 14 }}>
          {!user || user.role === 'admin' || user.role === 'hr' ? (
            <div className="field">
              <label>Select Employee</label>
              <select
                value={employeeCode}
                onChange={(e) => setEmployeeCode(e.target.value)}
              >
                {directory.map((emp) => (
                  <option key={emp.employee_code} value={emp.employee_code}>
                    {emp.employee_code} — {emp.full_name} ({emp.department})
                  </option>
                ))}
              </select>
            </div>
          ) : (
            <div className="alert alert-info" style={{ marginBottom: 0 }}>
              Marking attendance as: <strong>{user.employee_code} — {user.full_name}</strong>
            </div>
          )}

          <div className="field">
            <label>Action</label>
            <select value={action} onChange={(e) => setAction(e.target.value)}>
              <option value="auto">Auto (Check-In first, then Check-Out)</option>
              <option value="check_in">Check-In</option>
              <option value="check_out">Check-Out</option>
            </select>
          </div>

          <div className="field">
            <label>Scanned QR Token</label>
            <input
              value={token}
              onChange={(e) => setToken(e.target.value)}
              placeholder="Populated automatically when scanning QR"
            />
          </div>

          <button className="btn btn-accent" type="submit" disabled={submitting}>
            {submitting ? 'Verifying Wi-Fi & Recording...' : 'Confirm Attendance Check-In / Out'}
          </button>
        </form>
      </div>

      {showCamera && (
        <QrScannerModal
          onDetected={handleCameraDetected}
          onClose={() => setShowCamera(false)}
        />
      )}
    </div>
  );
}
