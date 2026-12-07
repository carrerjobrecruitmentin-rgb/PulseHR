import React, { useEffect, useState } from 'react';
import { Database, ExternalLink, Globe } from 'lucide-react';
import { apiRequest } from '../api';

export default function DBeaverSeoPage() {
  const [info, setInfo] = useState(null);

  useEffect(() => {
    apiRequest('/api/system/db-info').then(setInfo).catch(() => {});
  }, []);

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">DBeaver Database &amp; SEO Integration</h1>
          <p className="page-subtitle">
            Inspect live SQLite/PostgreSQL storage in DBeaver and verify search engine optimization endpoints.
          </p>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-title">
            <Database size={18} color="var(--primary)" /> Connect DBeaver to PulseHR Database
          </div>
          {info ? (
            <div style={{ display: 'grid', gap: 10, fontSize: '0.92rem' }}>
              <div>
                <strong>Active Engine:</strong> {info.engine} (Driver: {info.dbeaver_driver})
              </div>
              {info.sqlite_file_path && (
                <div>
                  <strong>SQLite File Path:</strong>
                  <div
                    style={{
                      marginTop: 6,
                      padding: 10,
                      borderRadius: 8,
                      background: 'var(--bg)',
                      border: '1px solid var(--border)',
                      fontFamily: 'monospace',
                      fontSize: '0.84rem',
                      wordBreak: 'break-all',
                    }}
                  >
                    {info.sqlite_file_path}
                  </div>
                </div>
              )}
              <div>
                <strong>Schema SQL Reference:</strong> <code>{info.schema_reference}</code>
              </div>
              <div className="alert alert-info" style={{ marginTop: 8, marginBottom: 0 }}>
                <strong>DBeaver Steps (Do NOT use PostgreSQL localhost:5432 locally):</strong>
                <ol style={{ marginLeft: 18, marginTop: 6, display: 'grid', gap: 4 }}>
                  <li>Open DBeaver &rarr; Database &rarr; New Database Connection.</li>
                  <li>Select <strong>SQLite</strong> (not PostgreSQL).</li>
                  <li>Click <strong>Browse...</strong> and select the SQLite file path shown above (<code>data/hrms.db</code>).</li>
                  <li>Click Test Connection (DBeaver will auto-download the SQLite JDBC driver if needed) &rarr; Finish.</li>
                  <li>Browse tables: <code>employees</code>, <code>attendance_policies</code>, <code>wifi_configs</code>, <code>attendance_logs</code>, <code>payroll_runs</code>, <code>payslips</code>.</li>
                </ol>
              </div>
            </div>
          ) : (
            <p style={{ color: 'var(--muted)' }}>Loading database info...</p>
          )}
        </div>

        <div className="card">
          <div className="card-title">
            <Globe size={18} color="var(--accent)" /> SEO Endpoints &amp; Metadata
          </div>
          <p style={{ color: 'var(--muted)', fontSize: '0.92rem', marginBottom: 14 }}>
            PulseHR serves a pre-rendered semantic HTML5 landing page at <code>/</code> with
            OpenGraph, Twitter Cards, canonical links, JSON-LD <code>SoftwareApplication</code> +{' '}
            <code>FAQPage</code> schemas, plus dynamic XML sitemap and robots directives.
          </p>
          <div style={{ display: 'grid', gap: 10 }}>
            <a href="/" className="btn btn-outline" style={{ justifyContent: 'space-between' }}>
              <span>Semantic SEO Landing Page (/)</span>
              <ExternalLink size={15} />
            </a>
            <a href="/sitemap.xml" className="btn btn-outline" style={{ justifyContent: 'space-between' }}>
              <span>Dynamic XML Sitemap (/sitemap.xml)</span>
              <ExternalLink size={15} />
            </a>
            <a href="/robots.txt" className="btn btn-outline" style={{ justifyContent: 'space-between' }}>
              <span>Robots Crawl Rules (/robots.txt)</span>
              <ExternalLink size={15} />
            </a>
            <a href="/docs" className="btn btn-outline" style={{ justifyContent: 'space-between' }}>
              <span>FastAPI Interactive API Docs (/docs)</span>
              <ExternalLink size={15} />
            </a>
          </div>
        </div>
      </div>
    </div>
  );
}
