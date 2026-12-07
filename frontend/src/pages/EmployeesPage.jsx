import React, { useEffect, useState } from 'react';
import { UserPlus, Users } from 'lucide-react';
import { apiRequest, formatINR } from '../api';

export default function EmployeesPage({ user }) {
  const [employees, setEmployees] = useState([]);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [form, setForm] = useState({
    employee_code: '',
    full_name: '',
    email: '',
    password: 'Welcome@123',
    role: 'employee',
    department: 'Engineering',
    designation: 'Software Engineer',
    annual_ctc: 600000,
    basic_pct: 40,
    hra_pct: 50,
    pf_enabled: true,
    pf_capped_15k: true,
    esi_enabled: false,
    professional_tax: 200,
    tds_monthly: 0,
  });

  const isAdminOrHr = user?.role === 'admin' || user?.role === 'hr';

  async function loadEmployees() {
    try {
      const data = await apiRequest('/api/employees');
      setEmployees(data);
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    if (user) loadEmployees();
  }, [user]);

  async function handleCreate(e) {
    e.preventDefault();
    setError('');
    setMessage('');
    try {
      await apiRequest('/api/employees', {
        method: 'POST',
        body: JSON.stringify({
          ...form,
          annual_ctc: Number(form.annual_ctc),
          basic_pct: Number(form.basic_pct),
          hra_pct: Number(form.hra_pct),
          professional_tax: Number(form.professional_tax),
          tds_monthly: Number(form.tds_monthly),
        }),
      });
      setMessage(`Employee ${form.employee_code.toUpperCase()} added to DBeaver database.`);
      setForm({
        ...form,
        employee_code: '',
        full_name: '',
        email: '',
      });
      loadEmployees();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Employee Directory &amp; CTC Setup</h1>
          <p className="page-subtitle">
            Manage employee profiles, salary CTC structure, and PF/ESI/PT statutory deductions.
          </p>
        </div>
      </div>

      {message && <div className="alert alert-success">{message}</div>}
      {error && <div className="alert alert-error">{error}</div>}

      {isAdminOrHr && (
        <div className="card" style={{ marginBottom: 22 }}>
          <div className="card-title">
            <UserPlus size={18} color="var(--primary)" /> Add New Employee
          </div>
          <form onSubmit={handleCreate} style={{ display: 'grid', gap: 14 }}>
            <div className="form-grid">
              <div className="field">
                <label>Employee Code</label>
                <input
                  placeholder="EMP005"
                  value={form.employee_code}
                  onChange={(e) => setForm({ ...form, employee_code: e.target.value })}
                  required
                />
              </div>
              <div className="field">
                <label>Full Name</label>
                <input
                  placeholder="Rohan Verma"
                  value={form.full_name}
                  onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                  required
                />
              </div>
              <div className="field">
                <label>Work Email</label>
                <input
                  type="email"
                  placeholder="rohan@pulsehr.local"
                  value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })}
                  required
                />
              </div>
              <div className="field">
                <label>Initial Password</label>
                <input
                  type="password"
                  value={form.password}
                  onChange={(e) => setForm({ ...form, password: e.target.value })}
                  required
                />
              </div>
              <div className="field">
                <label>Role</label>
                <select
                  value={form.role}
                  onChange={(e) => setForm({ ...form, role: e.target.value })}
                >
                  <option value="employee">Employee</option>
                  <option value="hr">HR Manager</option>
                  <option value="admin">Admin</option>
                </select>
              </div>
              <div className="field">
                <label>Department</label>
                <input
                  value={form.department}
                  onChange={(e) => setForm({ ...form, department: e.target.value })}
                />
              </div>
              <div className="field">
                <label>Designation</label>
                <input
                  value={form.designation}
                  onChange={(e) => setForm({ ...form, designation: e.target.value })}
                />
              </div>
              <div className="field">
                <label>Annual CTC (INR)</label>
                <input
                  type="number"
                  value={form.annual_ctc}
                  onChange={(e) => setForm({ ...form, annual_ctc: e.target.value })}
                  required
                />
              </div>
              <div className="field">
                <label>Basic (% of CTC)</label>
                <input
                  type="number"
                  value={form.basic_pct}
                  onChange={(e) => setForm({ ...form, basic_pct: e.target.value })}
                />
              </div>
              <div className="field">
                <label>HRA (% of Basic)</label>
                <input
                  type="number"
                  value={form.hra_pct}
                  onChange={(e) => setForm({ ...form, hra_pct: e.target.value })}
                />
              </div>
              <div className="field">
                <label>Professional Tax (Monthly)</label>
                <input
                  type="number"
                  value={form.professional_tax}
                  onChange={(e) => setForm({ ...form, professional_tax: e.target.value })}
                />
              </div>
              <div className="field">
                <label>TDS (Monthly)</label>
                <input
                  type="number"
                  value={form.tds_monthly}
                  onChange={(e) => setForm({ ...form, tds_monthly: e.target.value })}
                />
              </div>
            </div>

            <div style={{ display: 'flex', gap: 18, flexWrap: 'wrap' }}>
              <label className="checkbox-row">
                <input
                  type="checkbox"
                  checked={form.pf_enabled}
                  onChange={(e) => setForm({ ...form, pf_enabled: e.target.checked })}
                />
                <span>Enable PF (12% Employee + 12% Employer)</span>
              </label>
              <label className="checkbox-row">
                <input
                  type="checkbox"
                  checked={form.pf_capped_15k}
                  onChange={(e) => setForm({ ...form, pf_capped_15k: e.target.checked })}
                />
                <span>Cap PF Wage at ₹15,000/mo (₹1,800 max)</span>
              </label>
              <label className="checkbox-row">
                <input
                  type="checkbox"
                  checked={form.esi_enabled}
                  onChange={(e) => setForm({ ...form, esi_enabled: e.target.checked })}
                />
                <span>Enable ESI (if Gross &le; ₹21,000)</span>
              </label>
            </div>

            <div>
              <button className="btn btn-primary" type="submit">
                <UserPlus size={15} /> Create Employee
              </button>
            </div>
          </form>
        </div>
      )}

      <div className="card">
        <div className="card-title">
          <Users size={18} color="var(--accent)" /> Employees ({employees.length})
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Code</th>
                <th>Name</th>
                <th>Email</th>
                <th>Role</th>
                <th>Department</th>
                <th>Annual CTC</th>
                <th>PF Rule</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {employees.map((emp) => (
                <tr key={emp.id}>
                  <td>
                    <strong>{emp.employee_code}</strong>
                  </td>
                  <td>{emp.full_name}</td>
                  <td>{emp.email}</td>
                  <td>
                    <span className="badge badge-info">{emp.role}</span>
                  </td>
                  <td>
                    {emp.department} ({emp.designation})
                  </td>
                  <td>{formatINR(emp.annual_ctc)}</td>
                  <td>
                    {emp.pf_enabled
                      ? emp.pf_capped_15k
                        ? '12% (₹15k cap)'
                        : '12% Actual'
                      : 'Off'}
                  </td>
                  <td>
                    <span className={`badge ${emp.is_active ? 'badge-success' : 'badge-danger'}`}>
                      {emp.is_active ? 'Active' : 'Inactive'}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
