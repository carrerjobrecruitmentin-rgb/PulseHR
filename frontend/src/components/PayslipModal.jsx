import React from 'react';
import { Printer, X } from 'lucide-react';
import { formatINR } from '../api';

export default function PayslipModal({ payslip, onClose }) {
  if (!payslip) return null;

  return (
    <div className="modal-backdrop">
      <div className="modal-card">
        <div
          className="no-print"
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            marginBottom: 16,
          }}
        >
          <h3>Monthly Payslip — {payslip.month}</h3>
          <div style={{ display: 'flex', gap: 8 }}>
            <button className="btn btn-primary" onClick={() => window.print()}>
              <Printer size={15} /> Print / Save PDF
            </button>
            <button className="btn btn-outline" onClick={onClose}>
              <X size={15} />
            </button>
          </div>
        </div>

        <div
          style={{
            border: '1px solid var(--border)',
            borderRadius: 12,
            padding: 20,
          }}
        >
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              borderBottom: '1px solid var(--border)',
              paddingBottom: 12,
              marginBottom: 14,
            }}
          >
            <div>
              <h2 style={{ fontSize: '1.2rem' }}>PulseHR Technologies</h2>
              <p style={{ color: 'var(--muted)', fontSize: '0.85rem' }}>
                Salary Statement for {payslip.month}
              </p>
            </div>
            <div style={{ textAlign: 'right', fontSize: '0.88rem' }}>
              <div>
                <strong>{payslip.employee_name}</strong> ({payslip.employee_code})
              </div>
              <div style={{ color: 'var(--muted)' }}>
                {payslip.designation} &middot; {payslip.department}
              </div>
            </div>
          </div>

          <div className="grid-4" style={{ marginBottom: 16 }}>
            <div>
              <div className="stat-label">Working Days</div>
              <strong>{payslip.working_days}</strong>
            </div>
            <div>
              <div className="stat-label">Paid Days</div>
              <strong>{payslip.paid_days}</strong>
            </div>
            <div>
              <div className="stat-label">Late / Half Days</div>
              <strong>
                {payslip.late_days} / {payslip.half_days}
              </strong>
            </div>
            <div>
              <div className="stat-label">LOP Days</div>
              <strong>{payslip.lop_days}</strong>
            </div>
          </div>

          <div className="grid-2">
            <div>
              <h4 style={{ marginBottom: 8, color: 'var(--accent)' }}>Earnings</h4>
              <table>
                <tbody>
                  <tr>
                    <td>Basic Pay</td>
                    <td style={{ textAlign: 'right' }}>{formatINR(payslip.basic_pay)}</td>
                  </tr>
                  <tr>
                    <td>HRA</td>
                    <td style={{ textAlign: 'right' }}>{formatINR(payslip.hra_pay)}</td>
                  </tr>
                  <tr>
                    <td>Special Allowance</td>
                    <td style={{ textAlign: 'right' }}>{formatINR(payslip.special_allowance)}</td>
                  </tr>
                  <tr>
                    <td>
                      <strong>Gross Earned</strong>
                    </td>
                    <td style={{ textAlign: 'right' }}>
                      <strong>{formatINR(payslip.gross_earned)}</strong>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>

            <div>
              <h4 style={{ marginBottom: 8, color: 'var(--warn)' }}>Deductions</h4>
              <table>
                <tbody>
                  <tr>
                    <td>Employee PF (12%)</td>
                    <td style={{ textAlign: 'right' }}>{formatINR(payslip.pf_employee)}</td>
                  </tr>
                  <tr>
                    <td>ESI (0.75%)</td>
                    <td style={{ textAlign: 'right' }}>{formatINR(payslip.esi_employee)}</td>
                  </tr>
                  <tr>
                    <td>Professional Tax</td>
                    <td style={{ textAlign: 'right' }}>{formatINR(payslip.professional_tax)}</td>
                  </tr>
                  <tr>
                    <td>TDS</td>
                    <td style={{ textAlign: 'right' }}>{formatINR(payslip.tds)}</td>
                  </tr>
                  <tr>
                    <td>
                      <strong>Total Deductions</strong>
                    </td>
                    <td style={{ textAlign: 'right' }}>
                      <strong>{formatINR(payslip.total_deductions)}</strong>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <div
            style={{
              marginTop: 18,
              padding: 14,
              borderRadius: 10,
              background: 'rgba(16, 185, 129, 0.12)',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              flexWrap: 'wrap',
              gap: 10,
            }}
          >
            <div>
              <div style={{ fontSize: '0.84rem', color: 'var(--muted)' }}>
                Employer PF Contribution (part of CTC): {formatINR(payslip.pf_employer)} / mo | Annual CTC:{' '}
                {formatINR(payslip.annual_ctc)}
              </div>
            </div>
            <div style={{ fontSize: '1.2rem', fontWeight: 800, color: 'var(--accent)' }}>
              Net Take-Home: {formatINR(payslip.net_pay)}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
