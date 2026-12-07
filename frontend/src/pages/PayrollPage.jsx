import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Calculator, Download, FileText, Play } from 'lucide-react';
import { apiRequest, formatINR } from '../api';
import PayslipModal from '../components/PayslipModal';

export default function PayrollPage({ user }) {
  const isAdminOrHr = user?.role === 'admin' || user?.role === 'hr';
  const currentMonth = new Date().toISOString().slice(0, 7);

  const [calcInput, setCalcInput] = useState({
    annual_ctc: 600000,
    basic_pct: 40,
    hra_pct: 50,
    pf_enabled: true,
    pf_capped_15k: true,
    esi_enabled: false,
    professional_tax: 200,
    tds_monthly: 0,
    working_days: 22,
    paid_days: 22,
  });
  const [breakdown, setBreakdown] = useState(null);

  const [runMonth, setRunMonth] = useState(currentMonth);
  const [payslips, setPayslips] = useState([]);
  const [selectedPayslip, setSelectedPayslip] = useState(null);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  async function calculateCtc(inputObj = calcInput) {
    try {
      const res = await apiRequest('/api/payroll/calculate-ctc', {
        method: 'POST',
        body: JSON.stringify({
          ...inputObj,
          annual_ctc: Number(inputObj.annual_ctc),
          basic_pct: Number(inputObj.basic_pct),
          hra_pct: Number(inputObj.hra_pct),
          professional_tax: Number(inputObj.professional_tax),
          tds_monthly: Number(inputObj.tds_monthly),
          working_days: Number(inputObj.working_days),
          paid_days: Number(inputObj.paid_days),
        }),
      });
      setBreakdown(res);
    } catch (err) {
      setError(err.message);
    }
  }

  async function loadPayslips() {
    if (!user) return;
    try {
      const data = await apiRequest('/api/payroll/payslips');
      setPayslips(data);
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    calculateCtc();
    loadPayslips();
  }, [user]);

  async function handleRunPayroll() {
    setError('');
    setMessage('');
    try {
      const res = await apiRequest('/api/payroll/run', {
        method: 'POST',
        body: JSON.stringify({ month: runMonth }),
      });
      setMessage(
        `Payroll processed for ${res.run.month}: Net Payout ${formatINR(
          res.run.total_net_pay
        )} | Total Employee PF ${formatINR(res.run.total_pf_employee)}`
      );
      loadPayslips();
    } catch (err) {
      setError(err.message);
    }
  }

  function exportPayslipsCsv() {
    if (!payslips.length) return;
    const headers = [
      'Month',
      'Employee Code',
      'Employee Name',
      'Working Days',
      'Paid Days',
      'LOP Days',
      'Annual CTC',
      'Basic',
      'HRA',
      'Special Allowance',
      'Gross Earned',
      'Employee PF',
      'Employer PF',
      'ESI',
      'PT',
      'TDS',
      'Net Pay',
    ];
    const rows = payslips.map((p) => [
      p.month,
      p.employee_code,
      `"${p.employee_name}"`,
      p.working_days,
      p.paid_days,
      p.lop_days,
      p.annual_ctc,
      p.basic_pay,
      p.hra_pay,
      p.special_allowance,
      p.gross_earned,
      p.pf_employee,
      p.pf_employer,
      p.esi_employee,
      p.professional_tax,
      p.tds,
      p.net_pay,
    ]);
    const csv = [headers.join(','), ...rows.map((r) => r.join(','))].join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `pulsehr-payslips-${runMonth}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">CTC Payroll &amp; PF Deduction Engine</h1>
          <p className="page-subtitle">
            Simulate CTC to Net In-Hand Salary with PF (12%), ESI, PT, TDS, and attendance-linked LOP.
          </p>
        </div>
      </div>

      {message && <div className="alert alert-success">{message}</div>}
      {error && <div className="alert alert-error">{error}</div>}

      {/* CTC Calculator */}
      <div className="grid-2" style={{ marginBottom: 22 }}>
        <div className="card">
          <div className="card-title">
            <Calculator size={18} color="var(--primary)" /> CTC &amp; PF Inputs
          </div>
          <div className="form-grid" style={{ marginBottom: 14 }}>
            <div className="field">
              <label>Annual CTC (INR)</label>
              <input
                type="number"
                value={calcInput.annual_ctc}
                onChange={(e) => setCalcInput({ ...calcInput, annual_ctc: e.target.value })}
              />
            </div>
            <div className="field">
              <label>Basic (% of CTC)</label>
              <input
                type="number"
                value={calcInput.basic_pct}
                onChange={(e) => setCalcInput({ ...calcInput, basic_pct: e.target.value })}
              />
            </div>
            <div className="field">
              <label>HRA (% of Basic)</label>
              <input
                type="number"
                value={calcInput.hra_pct}
                onChange={(e) => setCalcInput({ ...calcInput, hra_pct: e.target.value })}
              />
            </div>
            <div className="field">
              <label>Professional Tax / Mo</label>
              <input
                type="number"
                value={calcInput.professional_tax}
                onChange={(e) =>
                  setCalcInput({ ...calcInput, professional_tax: e.target.value })
                }
              />
            </div>
            <div className="field">
              <label>TDS / Month</label>
              <input
                type="number"
                value={calcInput.tds_monthly}
                onChange={(e) => setCalcInput({ ...calcInput, tds_monthly: e.target.value })}
              />
            </div>
            <div className="field">
              <label>Working Days / Paid Days</label>
              <div style={{ display: 'flex', gap: 8 }}>
                <input
                  type="number"
                  value={calcInput.working_days}
                  onChange={(e) => setCalcInput({ ...calcInput, working_days: e.target.value })}
                />
                <input
                  type="number"
                  step="0.5"
                  value={calcInput.paid_days}
                  onChange={(e) => setCalcInput({ ...calcInput, paid_days: e.target.value })}
                />
              </div>
            </div>
          </div>

          <div style={{ display: 'grid', gap: 8, marginBottom: 14 }}>
            <label className="checkbox-row">
              <input
                type="checkbox"
                checked={calcInput.pf_enabled}
                onChange={(e) => setCalcInput({ ...calcInput, pf_enabled: e.target.checked })}
              />
              <span>Include EPF (12% Employee Deduction + 12% Employer CTC Contribution)</span>
            </label>
            <label className="checkbox-row">
              <input
                type="checkbox"
                checked={calcInput.pf_capped_15k}
                onChange={(e) => setCalcInput({ ...calcInput, pf_capped_15k: e.target.checked })}
              />
              <span>Apply ₹15,000 Statutory Wage Cap (Max ₹1,800/mo PF)</span>
            </label>
            <label className="checkbox-row">
              <input
                type="checkbox"
                checked={calcInput.esi_enabled}
                onChange={(e) => setCalcInput({ ...calcInput, esi_enabled: e.target.checked })}
              />
              <span>Apply ESI (0.75% Employee / 3.25% Employer if Gross &le; ₹21,000)</span>
            </label>
          </div>

          <button className="btn btn-primary" onClick={() => calculateCtc(calcInput)}>
            <Calculator size={15} /> Recalculate CTC &amp; PF
          </button>
        </div>

        <div className="card">
          <div className="card-title">Monthly Salary &amp; PF Breakdown</div>
          {breakdown ? (
            <>
              <div className="grid-2" style={{ marginBottom: 14 }}>
                <div className="card" style={{ background: 'var(--bg)' }}>
                  <div className="stat-label">Monthly CTC</div>
                  <div className="stat-value" style={{ fontSize: '1.3rem' }}>
                    {formatINR(breakdown.monthly_ctc)}
                  </div>
                </div>
                <div className="card" style={{ background: 'rgba(16,185,129,0.08)' }}>
                  <div className="stat-label">Net In-Hand Salary</div>
                  <div className="stat-value" style={{ fontSize: '1.3rem', color: 'var(--accent)' }}>
                    {formatINR(breakdown.net_pay)}
                  </div>
                </div>
              </div>
              <div className="table-wrap">
                <table>
                  <tbody>
                    <tr>
                      <td>Basic Salary</td>
                      <td style={{ textAlign: 'right' }}>{formatINR(breakdown.basic_monthly)}</td>
                    </tr>
                    <tr>
                      <td>HRA</td>
                      <td style={{ textAlign: 'right' }}>{formatINR(breakdown.hra_monthly)}</td>
                    </tr>
                    <tr>
                      <td>Special Allowance</td>
                      <td style={{ textAlign: 'right' }}>
                        {formatINR(breakdown.special_allowance_monthly)}
                      </td>
                    </tr>
                    <tr>
                      <td>
                        <strong>Gross Salary Earned</strong>
                      </td>
                      <td style={{ textAlign: 'right' }}>
                        <strong>{formatINR(breakdown.gross_earned)}</strong>
                      </td>
                    </tr>
                    <tr>
                      <td>Employee PF Deduction (12%)</td>
                      <td style={{ textAlign: 'right', color: 'var(--warn)' }}>
                        -{formatINR(breakdown.pf_employee)}
                      </td>
                    </tr>
                    <tr>
                      <td>Employer PF Contribution (in CTC)</td>
                      <td style={{ textAlign: 'right', color: 'var(--muted)' }}>
                        {formatINR(breakdown.pf_employer)}
                      </td>
                    </tr>
                    <tr>
                      <td>ESI + Professional Tax + TDS</td>
                      <td style={{ textAlign: 'right', color: 'var(--warn)' }}>
                        -
                        {formatINR(
                          breakdown.esi_employee + breakdown.professional_tax + breakdown.tds
                        )}
                      </td>
                    </tr>
                    <tr>
                      <td>Annual Combined PF Corpus (Emp + Empr)</td>
                      <td style={{ textAlign: 'right', color: 'var(--primary)' }}>
                        {formatINR(breakdown.annual_pf_total)} / yr
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </>
          ) : (
            <p style={{ color: 'var(--muted)' }}>Calculating...</p>
          )}
        </div>
      </div>

      {/* Monthly Payroll Run */}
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
            <FileText size={18} color="var(--accent)" /> Monthly Attendance-Linked Payroll &amp; Payslips
          </div>

          <div style={{ display: 'flex', gap: 10, alignItems: 'center', flexWrap: 'wrap' }}>
            {isAdminOrHr && (
              <>
                <input
                  type="month"
                  value={runMonth}
                  onChange={(e) => setRunMonth(e.target.value)}
                  style={{
                    padding: '8px 12px',
                    borderRadius: 9,
                    border: '1px solid var(--border)',
                    background: 'var(--bg)',
                    color: 'var(--text)',
                  }}
                />
                <button className="btn btn-accent" onClick={handleRunPayroll}>
                  <Play size={15} /> Run Payroll for {runMonth}
                </button>
              </>
            )}
            {payslips.length > 0 && (
              <button className="btn btn-outline" onClick={exportPayslipsCsv}>
                <Download size={15} /> Export CSV
              </button>
            )}
          </div>
        </div>

        {!user ? (
          <div className="alert alert-info">
            <Link to="/login" style={{ textDecoration: 'underline', fontWeight: 700 }}>
              Sign in as HR/Admin
            </Link>{' '}
            to process monthly payroll runs and generate printable employee payslips.
          </div>
        ) : payslips.length === 0 ? (
          <p style={{ color: 'var(--muted)' }}>
            No payslips generated yet. {isAdminOrHr ? 'Select a month above and click Run Payroll.' : ''}
          </p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Month</th>
                  <th>Code</th>
                  <th>Employee</th>
                  <th>Paid / Work Days</th>
                  <th>Gross Earned</th>
                  <th>Emp PF</th>
                  <th>Total Ded.</th>
                  <th>Net Pay</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {payslips.map((p) => (
                  <tr key={p.id}>
                    <td>{p.month}</td>
                    <td>{p.employee_code}</td>
                    <td>{p.employee_name}</td>
                    <td>
                      {p.paid_days} / {p.working_days}
                    </td>
                    <td>{formatINR(p.gross_earned)}</td>
                    <td>{formatINR(p.pf_employee)}</td>
                    <td>{formatINR(p.total_deductions)}</td>
                    <td>
                      <strong style={{ color: 'var(--accent)' }}>{formatINR(p.net_pay)}</strong>
                    </td>
                    <td>
                      <button
                        className="btn btn-outline"
                        onClick={() => setSelectedPayslip(p)}
                      >
                        View Payslip
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <PayslipModal
        payslip={selectedPayslip}
        onClose={() => setSelectedPayslip(null)}
      />
    </div>
  );
}
