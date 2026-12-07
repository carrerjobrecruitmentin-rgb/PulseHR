import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import {
  Building2,
  Calculator,
  CalendarCheck,
  Database,
  LayoutDashboard,
  LogOut,
  QrCode,
  Users,
} from 'lucide-react';

export default function Navbar({ user, onLogout }) {
  const location = useLocation();
  const isAdminOrHr = user?.role === 'admin' || user?.role === 'hr';

  const navItems = [
    { to: '/', label: 'Dashboard', icon: LayoutDashboard },
    { to: '/attendance', label: 'QR & Attendance Policy', icon: CalendarCheck },
    { to: '/scan', label: 'Scan Check-In', icon: QrCode },
    { to: '/payroll', label: 'CTC & PF Payroll', icon: Calculator },
    ...(isAdminOrHr ? [{ to: '/employees', label: 'Employees', icon: Users }] : []),
    { to: '/dbeaver', label: 'DBeaver & SEO', icon: Database },
  ];

  return (
    <header className="topbar no-print">
      <div className="topbar-inner">
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          <Link to="/" className="brand">
            <span className="brand-icon">HR</span>
            <span>PulseHR</span>
          </Link>
          <a
            href="/"
            className="badge badge-info"
            title="Public SEO Landing Page"
          >
            <Building2 size={13} /> SEO Home
          </a>
        </div>

        <nav className="nav-tabs" aria-label="Portal Navigation">
          {navItems.map(({ to, label, icon: Icon }) => {
            const active =
              to === '/'
                ? location.pathname === '/'
                : location.pathname.startsWith(to);
            return (
              <Link
                key={to}
                to={to}
                className={`nav-tab ${active ? 'active' : ''}`}
              >
                <Icon size={16} />
                <span>{label}</span>
              </Link>
            );
          })}
        </nav>

        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          {user ? (
            <>
              <span className="badge badge-success">
                {user.employee_code} ({user.role.toUpperCase()})
              </span>
              <button className="btn btn-outline" onClick={onLogout} title="Sign Out">
                <LogOut size={15} />
              </button>
            </>
          ) : (
            <Link to="/login" className="btn btn-primary">
              Sign In
            </Link>
          )}
        </div>
      </div>
    </header>
  );
}
