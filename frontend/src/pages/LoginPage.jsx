import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { KeyRound, ShieldCheck } from 'lucide-react';
import { apiRequest, setStoredAuth } from '../api';

export default function LoginPage({ onLogin }) {
  const [email, setEmail] = useState('admin@pulsehr.local');
  const [password, setPassword] = useState('Admin@123');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  async function handleSubmit(e, customEmail, customPass) {
    if (e) e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const data = await apiRequest('/api/auth/login', {
        method: 'POST',
        body: JSON.stringify({
          email: customEmail || email,
          password: customPass || password,
        }),
      });
      setStoredAuth(data.access_token, data.user);
      onLogin(data.user);
      navigate('/');
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={{ maxWidth: 460, margin: '40px auto' }}>
      <div className="card">
        <div className="card-title">
          <KeyRound size={20} color="var(--primary)" /> Sign In to PulseHR Portal
        </div>
        <p style={{ color: 'var(--muted)', fontSize: '0.9rem', marginBottom: 18 }}>
          Access QR Wi-Fi attendance, attendance policy settings, employee directory, and CTC/PF payroll.
        </p>

        {error && <div className="alert alert-error">{error}</div>}

        <form onSubmit={handleSubmit} style={{ display: 'grid', gap: 14 }}>
          <div className="field">
            <label htmlFor="login-email">Work Email</label>
            <input
              id="login-email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </div>
          <div className="field">
            <label htmlFor="login-pass">Password</label>
            <input
              id="login-pass"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </div>
          <button className="btn btn-primary" type="submit" disabled={loading}>
            {loading ? 'Signing in...' : 'Sign In'}
          </button>
        </form>

        <div style={{ marginTop: 22, paddingTop: 16, borderTop: '1px solid var(--border)' }}>
          <div
            style={{
              fontSize: '0.82rem',
              color: 'var(--muted)',
              marginBottom: 10,
              display: 'flex',
              alignItems: 'center',
              gap: 6,
            }}
          >
            <ShieldCheck size={15} /> Quick Demo Accounts
          </div>
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            <button
              type="button"
              className="btn btn-outline"
              onClick={() => handleSubmit(null, 'admin@pulsehr.local', 'Admin@123')}
            >
              Admin
            </button>
            <button
              type="button"
              className="btn btn-outline"
              onClick={() => handleSubmit(null, 'hr@pulsehr.local', 'Hr@12345')}
            >
              HR Manager
            </button>
            <button
              type="button"
              className="btn btn-outline"
              onClick={() => handleSubmit(null, 'aarav@pulsehr.local', 'Emp@1234')}
            >
              Employee (Aarav)
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
