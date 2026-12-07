import React, { useState } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { getStoredUser, setStoredAuth } from './api';
import Navbar from './components/Navbar';
import AttendancePage from './pages/AttendancePage';
import DBeaverSeoPage from './pages/DBeaverSeoPage';
import DashboardPage from './pages/DashboardPage';
import EmployeesPage from './pages/EmployeesPage';
import LoginPage from './pages/LoginPage';
import PayrollPage from './pages/PayrollPage';
import ScanCheckinPage from './pages/ScanCheckinPage';

export default function App() {
  const [user, setUser] = useState(() => getStoredUser());

  function handleLogout() {
    setStoredAuth('', null);
    setUser(null);
  }

  return (
    <BrowserRouter basename="/app">
      <div className="app-shell">
        <Navbar user={user} onLogout={handleLogout} />
        <main className="main-content">
          <Routes>
            <Route path="/" element={<DashboardPage user={user} />} />
            <Route path="/login" element={<LoginPage onLogin={setUser} />} />
            <Route path="/attendance" element={<AttendancePage user={user} />} />
            <Route path="/scan" element={<ScanCheckinPage user={user} />} />
            <Route path="/payroll" element={<PayrollPage user={user} />} />
            <Route path="/employees" element={<EmployeesPage user={user} />} />
            <Route path="/dbeaver" element={<DBeaverSeoPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}
