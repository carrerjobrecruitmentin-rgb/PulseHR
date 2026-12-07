import React, { useEffect, useState } from 'react';
import { Pencil, Save, UserPlus, Users, X } from 'lucide-react';
import { apiRequest, formatINR } from '../api';

export default function EmployeesPage({ user }) {
  const [employees, setEmployees] = useState([]);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [editingEmp, setEditingEmp] = useState(null);
  const [savingEdit, setSavingEdit] = useState(false);

  const [form, setForm] = useState({
    employee_code: '',
    full_name: '',
    email: '',
    password: 'Welcome@123',
    role: 'employee',
    department: 'Engineering',
    designation: 'Software Engineer',
    annual_ctc: 600000,
    basic_pct: 50,
    pf_enabled: true,
    pf_capped_15k: true,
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
        }),
      });
      setMessage(`Employee ${form.employee_code.toUpperCase()} added to database.`);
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

  async function handleSaveEdit(e) {
    e.preventDefault();
    if (!editingEmp) return;
    setError('');
    setMessage('');
    setSavingEdit(true);
    try {
      await apiRequest(`/api/employees/${editingEmp.id}`, {
        method: 'PUT',
        body: JSON.stringify({
          full_name: editingEmp.full_name,
          role: editingEmp.role,
          department: editingEmp.department,
          designation: editingEmp.designation,
          annual_ctc: Number(editingEmp.annual_ctc),
          basic_pct: Number(editingEmp.basic_pct),
          pf_enabled: Boolean(editingEmp.pf_enabled),
          pf_capped_15k: Boolean(editingEmp.pf_capped_15k),
          is_active: Boolean(editingEmp.is_active),
        }),
      });
      setMessage(
        `Updated payroll & profile for ${editingEmp.employee_code} (${editingEmp.full_name}). Go to 'CTC & PF Payroll' and click Run Payroll to refresh monthly payslips.`
      );
      setEditingEmp(null);
      loadEmployees();
    } catch (err) {
      setError(err.message);
    } finally {
      setSavingEdit(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Employee Directory &amp; Salary Setup</h1>
          <p className="page-subtitle">
            Create new employees and edit Annual CTC, Basic Salary %, or PF Deduction settings anytime.
          </p>
        </div>
      </div>

      {message && <div className="alert alert-success">{message}</div>}
      {error && <div className="alert alert-error">{error}</div>}

      {isAdminOrHr && (
        <div className="card" style={{ marginBottom: 22 }}>
          <div className="card-title">
            <UserPlus size={18} color="var(--primary)" /> Create New Employee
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
                <label>Basic Salary (% of CTC)</label>
                <input
                  type="number"
                  min="20"
                  max="90"
                  value={form.basic_pct}
                  onChange={(e) => setForm({ ...form, basic_pct: e.target.value })}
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
                <th>Basic %</th>
                <th>PF Rule</th>
                <th>Status</th>
                {isAdminOrHr && <th>Action</th>}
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
                  <td>{emp.basic_pct}%</td>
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
                  {isAdminOrHr && (
                    <td>
                      <button
                        className="btn btn-outline"
                        onClick={() => setEditingEmp({ ...emp })}
                      >
                        <Pencil size={14} /> Edit Payroll
                      </button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Edit Employee Payroll & Details Modal */}
      {editingEmp && (
        <div className="modal-backdrop">
          <div className="modal-card">
            <div
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                marginBottom: 16,
              }}
            >
              <h3>
                Edit Payroll &amp; Profile — {editingEmp.employee_code} ({editingEmp.full_name})
              </h3>
              <button className="btn btn-outline" onClick={() => setEditingEmp(null)}>
                <X size={15} />
              </button>
            </div>

            <form onSubmit={handleSaveEdit} style={{ display: 'grid', gap: 14 }}>
              <div className="form-grid">
                <div className="field">
                  <label>Full Name</label>
                  <input
                    value={editingEmp.full_name}
                    onChange={(e) =>
                      setEditingEmp({ ...editingEmp, full_name: e.target.value })
                    }
                    required
                  />
                </div>
                <div className="field">
                  <label>Role</label>
                  <select
                    value={editingEmp.role}
                    onChange={(e) => setEditingEmp({ ...editingEmp, role: e.target.value })}
                  >
                    <option value="employee">Employee</option>
                    <option value="hr">HR Manager</option>
                    <option value="admin">Admin</option>
                  </select>
                </div>
                <div className="field">
                  <label>Department</label>
                  <input
                    value={editingEmp.department}
                    onChange={(e) =>
                      setEditingEmp({ ...editingEmp, department: e.target.value })
                    }
                  />
                </div>
                <div className="field">
                  <label>Designation</label>
                  <input
                    value={editingEmp.designation}
                    onChange={(e) =>
                      setEditingEmp({ ...editingEmp, designation: e.target.value })
                    }
                  />
                </div>
                <div className="field">
                  <label>Annual CTC (INR)</label>
                  <input
                    type="number"
                    min="1000"
                    value={editingEmp.annual_ctc}
                    onChange={(e) =>
                      setEditingEmp({ ...editingEmp, annual_ctc: e.target.value })
                    }
                    required
                  />
                </div>
                <div className="field">
                  <label>Basic Salary (% of CTC)</label>
                  <input
                    type="number"
                    min="20"
                    max="90"
                    value={editingEmp.basic_pct}
                    onChange={(e) =>
                      setEditingEmp({ ...editingEmp, basic_pct: e.target.value })
                    }
                    required
                  />
                </div>
              </div>

              <div style={{ display: 'grid', gap: 8 }}>
                <label className="checkbox-row">
                  <input
                    type="checkbox"
                    checked={editingEmp.pf_enabled}
                    onChange={(e) =>
                      setEditingEmp({ ...editingEmp, pf_enabled: e.target.checked })
                    }
                  />
                  <span>Enable PF (12% Employee Deduction + 12% Employer Contribution)</span>
                </label>
                <label className="checkbox-row">
                  <input
                    type="checkbox"
                    checked={editingEmp.pf_capped_15k}
                    onChange={(e) =>
                      setEditingEmp({ ...editingEmp, pf_capped_15k: e.target.checked })
                    }
                  />
                  <span>Cap PF Calculation at ₹15,000 Basic Wage (Max ₹1,800/mo PF)</span>
                </label>
                <label className="checkbox-row">
                  <input
                    type="checkbox"
                    checked={editingEmp.is_active}
                    onChange={(e) =>
                      setEditingEmp({ ...editingEmp, is_active: e.target.checked })
                    }
                  />
                  <span>Employee Active (Included in Payroll &amp; Attendance)</span>
                </label>
              </div>

              <div style={{ display: 'flex', gap: 10, justifyContent: 'flex-end', marginTop: 8 }}>
                <button
                  type="button"
                  className="btn btn-outline"
                  onClick={() => setEditingEmp(null)}
                >
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary" disabled={savingEdit}>
                  <Save size={15} /> {savingEdit ? 'Saving...' : 'Save Payroll Changes'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
