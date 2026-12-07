from datetime import date
import json
from fastapi import Request

from app.services.qr_wifi import resolve_public_base_url


def build_robots_txt(request: Request) -> str:
    base_url = resolve_public_base_url(request)
    return (
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /api/\n"
        "Disallow: /app/scan\n\n"
        f"Sitemap: {base_url}/sitemap.xml\n"
    )


def build_sitemap_xml(request: Request) -> str:
    base_url = resolve_public_base_url(request)
    today = date.today().isoformat()
    urls = [
        {"loc": f"{base_url}/", "priority": "1.0", "changefreq": "weekly"},
        {"loc": f"{base_url}/app", "priority": "0.9", "changefreq": "weekly"},
        {"loc": f"{base_url}/app/payroll", "priority": "0.8", "changefreq": "weekly"},
        {"loc": f"{base_url}/app/attendance", "priority": "0.8", "changefreq": "weekly"},
    ]
    items = "\n".join(
        f"""  <url>
    <loc>{u['loc']}</loc>
    <lastmod>{today}</lastmod>
    <changefreq>{u['changefreq']}</changefreq>
    <priority>{u['priority']}</priority>
  </url>"""
        for u in urls
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{items}\n"
        "</urlset>\n"
    )


def build_seo_landing_html(request: Request) -> str:
    base_url = resolve_public_base_url(request)
    schema_org = {
        "@context": "https://schema.org",
        "@type": "SoftwareApplication",
        "name": "PulseHR — Python HRMS, QR Wi-Fi Attendance & CTC Payroll",
        "applicationCategory": "BusinessApplication",
        "operatingSystem": "Web, Windows, Linux, Android, iOS",
        "url": f"{base_url}/",
        "description": (
            "Modern Python-powered HRMS platform featuring rotating QR code attendance locked to "
            "office Wi-Fi, configurable attendance policies, CTC & PF payroll calculation, and "
            "DBeaver-ready SQLite/PostgreSQL database storage."
        ),
        "featureList": [
            "QR Code Employee Check-In & Check-Out",
            "Company Wi-Fi Network Verification (maze 5g / maze 5)",
            "Configurable Attendance Policy & Late Marks",
            "Automated CTC Breakdown & PF Deduction Calculator",
            "DBeaver Compatible SQLite & PostgreSQL Database",
        ],
        "offers": {
            "@type": "Offer",
            "price": "0",
            "priceCurrency": "INR",
        },
    }
    faq_schema = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": "How does Wi-Fi-verified QR code attendance work in PulseHR?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": (
                        "PulseHR displays a rotating HMAC-signed QR code at the office entrance. "
                        "When an employee scans it using a mobile phone connected to the company Wi-Fi "
                        "(e.g. maze 5g), the Python backend verifies both the cryptographic token and "
                        "the authorized office Wi-Fi subnet or router IP before recording attendance."
                    ),
                },
            },
            {
                "@type": "Question",
                "name": "How does PulseHR calculate CTC, Payroll, and PF deductions?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": (
                        "PulseHR decomposes Annual CTC into Basic, HRA, Special Allowance, and Employer PF, "
                        "applies attendance pro-rating for LOP and late marks, deducts 12% Employee PF "
                        "(with optional ₹15,000 statutory wage cap), Professional Tax, ESI, and TDS, and "
                        "generates monthly payslips."
                    ),
                },
            },
            {
                "@type": "Question",
                "name": "Can I inspect and manage the HRMS database in DBeaver?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": (
                        "Yes. PulseHR uses SQLAlchemy with an out-of-the-box SQLite database file "
                        "(data/hrms.db) and supports PostgreSQL via DATABASE_URL, allowing instant "
                        "connection from DBeaver."
                    ),
                },
            },
        ],
    }

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>PulseHR — Python HRMS, QR Wi-Fi Attendance &amp; CTC PF Payroll System</title>
  <meta name="description" content="Complete Python HRMS website with React frontend, DBeaver SQLite/PostgreSQL database, rotating QR code attendance locked to company Wi-Fi (maze 5g), attendance policy rules, and automated CTC &amp; PF payroll calculation." />
  <meta name="keywords" content="Python HRMS, QR code attendance system, Wi-Fi attendance check-in, CTC payroll calculator, PF deduction calculator, DBeaver HRMS database, FastAPI React HR software" />
  <meta name="robots" content="index, follow" />
  <link rel="canonical" href="{base_url}/" />

  <!-- Open Graph / Social SEO -->
  <meta property="og:type" content="website" />
  <meta property="og:title" content="PulseHR — Python HRMS, QR Wi-Fi Attendance &amp; CTC Payroll" />
  <meta property="og:description" content="Manage employee attendance with Wi-Fi-verified QR codes, enforce attendance policies, calculate CTC &amp; PF payroll, and connect DBeaver seamlessly." />
  <meta property="og:url" content="{base_url}/" />
  <meta property="og:site_name" content="PulseHR" />

  <!-- Twitter Card -->
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="PulseHR — Python HRMS &amp; QR Wi-Fi Attendance" />
  <meta name="twitter:description" content="Python FastAPI + React HRMS with QR Wi-Fi attendance (maze 5g), CTC &amp; PF payroll, and DBeaver database support." />

  <script type="application/ld+json">{json.dumps(schema_org)}</script>
  <script type="application/ld+json">{json.dumps(faq_schema)}</script>

  <style>
    :root {{
      --bg: #0b1120;
      --surface: #111827;
      --card: #1e293b;
      --border: #334155;
      --text: #f8fafc;
      --muted: #94a3b8;
      --primary: #38bdf8;
      --accent: #10b981;
      --warn: #f59e0b;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: radial-gradient(circle at top right, #1e293b 0%, var(--bg) 55%);
      color: var(--text);
      line-height: 1.6;
    }}
    a {{ color: inherit; text-decoration: none; }}
    .container {{ max-width: 1160px; margin: 0 auto; padding: 0 24px; }}
    header {{
      border-bottom: 1px solid rgba(148,163,184,.16);
      backdrop-filter: blur(10px);
      position: sticky; top: 0; z-index: 20;
      background: rgba(11,17,32,.85);
    }}
    .nav {{
      display: flex; align-items: center; justify-content: space-between;
      height: 70px;
    }}
    .brand {{ font-weight: 800; font-size: 1.25rem; letter-spacing: -.02em; display: flex; align-items: center; gap: 10px; }}
    .brand-badge {{
      background: linear-gradient(135deg, var(--primary), var(--accent));
      color: #06121f; padding: 4px 10px; border-radius: 8px; font-size: .8rem; font-weight: 800;
    }}
    .nav-links {{ display: flex; gap: 24px; align-items: center; font-size: .95rem; color: var(--muted); }}
    .nav-links a:hover {{ color: var(--text); }}
    .btn {{
      display: inline-flex; align-items: center; justify-content: center;
      padding: 11px 20px; border-radius: 10px; font-weight: 600; cursor: pointer; border: none;
      transition: transform .15s ease, opacity .15s ease;
    }}
    .btn:hover {{ transform: translateY(-1px); }}
    .btn-primary {{ background: linear-gradient(135deg, #38bdf8, #0ea5e9); color: #041322; }}
    .btn-outline {{ border: 1px solid var(--border); color: var(--text); background: rgba(30,41,59,.5); }}
    .hero {{ padding: 72px 0 48px; display: grid; grid-template-columns: 1.2fr 0.8fr; gap: 36px; align-items: center; }}
    .pill {{
      display: inline-block; padding: 6px 14px; border-radius: 999px; font-size: .82rem;
      background: rgba(56,189,248,.12); color: var(--primary); border: 1px solid rgba(56,189,248,.3);
      margin-bottom: 18px;
    }}
    h1 {{ font-size: clamp(2rem, 4vw, 3.2rem); line-height: 1.12; margin-bottom: 18px; letter-spacing: -.03em; }}
    .lead {{ color: var(--muted); font-size: 1.1rem; margin-bottom: 28px; }}
    .cta-row {{ display: flex; gap: 14px; flex-wrap: wrap; }}
    .calc-card {{
      background: var(--surface); border: 1px solid var(--border); border-radius: 16px;
      padding: 24px; box-shadow: 0 24px 60px rgba(0,0,0,.45);
    }}
    .calc-card h2 {{ font-size: 1.15rem; margin-bottom: 14px; }}
    .field {{ margin-bottom: 12px; }}
    .field label {{ display: block; font-size: .85rem; color: var(--muted); margin-bottom: 6px; }}
    .field input {{
      width: 100%; padding: 10px 12px; border-radius: 8px; border: 1px solid var(--border);
      background: var(--bg); color: var(--text); font-size: .95rem;
    }}
    .calc-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 16px; }}
    .stat {{ background: rgba(30,41,59,.7); padding: 12px; border-radius: 10px; border: 1px solid rgba(148,163,184,.12); }}
    .stat small {{ color: var(--muted); display: block; font-size: .78rem; }}
    .stat strong {{ font-size: 1.05rem; color: var(--accent); }}
    .section {{ padding: 56px 0; }}
    .section h2 {{ font-size: 1.9rem; margin-bottom: 12px; }}
    .section-sub {{ color: var(--muted); margin-bottom: 28px; max-width: 720px; }}
    .grid-3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; }}
    .feature {{
      background: rgba(30,41,59,.55); border: 1px solid var(--border); border-radius: 14px; padding: 22px;
    }}
    .feature h3 {{ font-size: 1.1rem; margin-bottom: 8px; color: var(--primary); }}
    .feature p {{ color: var(--muted); font-size: .94rem; }}
    .faq {{ display: grid; gap: 14px; }}
    details {{
      background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 16px 20px;
    }}
    summary {{ font-weight: 600; cursor: pointer; }}
    details p {{ color: var(--muted); margin-top: 10px; font-size: .94rem; }}
    footer {{ border-top: 1px solid rgba(148,163,184,.16); padding: 28px 0; color: var(--muted); font-size: .9rem; }}
    @media (max-width: 900px) {{
      .hero, .grid-3 {{ grid-template-columns: 1fr; }}
      .nav-links {{ display: none; }}
    }}
  </style>
</head>
<body>
  <header>
    <div class="container nav">
      <a class="brand" href="/">
        <span class="brand-badge">HR</span>
        <span>PulseHR</span>
      </a>
      <nav class="nav-links" aria-label="Main navigation">
        <a href="#features">Features</a>
        <a href="#attendance-wifi">QR &amp; Wi-Fi Policy</a>
        <a href="#payroll">CTC &amp; PF Payroll</a>
        <a href="#faq">FAQ</a>
      </nav>
      <div class="cta-row">
        <a class="btn btn-primary" href="/app">Open HRMS Portal</a>
      </div>
    </div>
  </header>

  <main>
    <section class="container hero">
      <div>
        <span class="pill">Python FastAPI + React + DBeaver Ready</span>
        <h1>Smart HRMS with Wi-Fi QR Attendance &amp; Automated CTC Payroll</h1>
        <p class="lead">
          Track employee check-ins via rotating QR codes verified on your office Wi-Fi
          (<strong>maze 5g / maze 5</strong>), enforce attendance policies, calculate CTC &amp; PF
          deductions automatically, and inspect every table directly in DBeaver.
        </p>
        <div class="cta-row">
          <a class="btn btn-primary" href="/app">Launch HRMS Dashboard</a>
          <a class="btn btn-outline" href="/app/attendance">Open QR Attendance Kiosk</a>
        </div>
      </div>

      <aside class="calc-card" aria-label="Quick CTC and PF Salary Calculator">
        <h2>Instant CTC &amp; PF Payroll Estimator</h2>
        <div class="field">
          <label for="quick-ctc">Annual CTC (INR)</label>
          <input id="quick-ctc" type="number" value="600000" min="100000" step="10000" />
        </div>
        <div class="field">
          <label for="quick-basic">Basic Salary (% of CTC)</label>
          <input id="quick-basic" type="number" value="40" min="20" max="70" />
        </div>
        <button class="btn btn-primary" style="width:100%" onclick="runQuickCalc()">Calculate Monthly Take-Home</button>
        <div class="calc-grid">
          <div class="stat"><small>Monthly Gross</small><strong id="out-gross">₹48,200</strong></div>
          <div class="stat"><small>Employee PF (12%)</small><strong id="out-pf">₹1,800</strong></div>
          <div class="stat"><small>Employer PF (12%)</small><strong id="out-epf">₹1,800</strong></div>
          <div class="stat"><small>Net In-Hand / Mo</small><strong id="out-net">₹46,200</strong></div>
        </div>
      </aside>
    </section>

    <section id="features" class="container section">
      <h2>Built for Modern HR Teams</h2>
      <p class="section-sub">
        A full-stack Python FastAPI backend paired with a responsive React interface and clean SQL schema
        designed for DBeaver management and cloud deployment.
      </p>
      <div class="grid-3">
        <article class="feature" id="attendance-wifi">
          <h3>QR Code + Office Wi-Fi Guard</h3>
          <p>
            Employees scan the live rotating QR code with their mobile camera. The backend validates the
            cryptographic token and verifies the phone is connected to your temporary office Wi-Fi
            (<strong>maze 5g / maze 5</strong>) before marking Check-In or Check-Out.
          </p>
        </article>
        <article class="feature" id="payroll">
          <h3>CTC, Payroll &amp; PF Deduction Engine</h3>
          <p>
            Break down Annual CTC into Basic, HRA, Special Allowance, Employer &amp; Employee PF (12% capped
            at ₹15,000 or uncapped), ESI, Professional Tax, TDS, and attendance-linked Loss of Pay.
          </p>
        </article>
        <article class="feature">
          <h3>Attendance Policy &amp; DBeaver SQL</h3>
          <p>
            Configure office timings, grace periods, half-day hour thresholds, and late-mark penalties.
            Connect DBeaver directly to <code>data/hrms.db</code> (SQLite) or PostgreSQL in production.
          </p>
        </article>
      </div>
    </section>

    <section id="faq" class="container section">
      <h2>Frequently Asked Questions</h2>
      <div class="faq">
        <details>
          <summary>How does the mobile QR attendance check company Wi-Fi (maze 5g)?</summary>
          <p>
            When employees connect their phones to your office Wi-Fi (maze 5g / maze 5), their scan
            requests originate from your office LAN subnet or office router public IP. PulseHR checks this
            against the configured Wi-Fi Guard policy and blocks check-ins from outside mobile data.
          </p>
        </details>
        <details>
          <summary>How do I connect DBeaver to the PulseHR database?</summary>
          <p>
            Open DBeaver, click New Database Connection, choose SQLite, and select
            <code>data/hrms.db</code> inside the project folder. For cloud hosting, switch
            <code>DATABASE_URL</code> to PostgreSQL and connect DBeaver with your Postgres credentials.
          </p>
        </details>
        <details>
          <summary>How is PF deduction calculated from CTC?</summary>
          <p>
            By default, Basic is 40% of CTC. Both Employer PF and Employee PF are 12% of Basic
            (optionally capped at the ₹15,000 statutory wage ceiling = ₹1,800/month). Employer PF is part
            of CTC while Employee PF is deducted from Gross Pay to compute Net In-Hand Salary.
          </p>
        </details>
      </div>
    </section>
  </main>

  <footer>
    <div class="container" style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:12px;">
      <span>&copy; {date.today().year} PulseHR — Python HRMS &amp; Payroll System</span>
      <span><a href="/sitemap.xml">Sitemap</a> &middot; <a href="/robots.txt">Robots.txt</a> &middot; <a href="/docs">API Docs</a></span>
    </div>
  </footer>

  <script>
    async function runQuickCalc() {{
      const ctc = Number(document.getElementById('quick-ctc').value || 600000);
      const basicPct = Number(document.getElementById('quick-basic').value || 40);
      try {{
        const res = await fetch('/api/payroll/calculate-ctc', {{
          method: 'POST',
          headers: {{ 'Content-Type': 'application/json' }},
          body: JSON.stringify({{ annual_ctc: ctc, basic_pct: basicPct, hra_pct: 50, pf_enabled: true, pf_capped_15k: true, professional_tax: 200 }})
        }});
        if (!res.ok) return;
        const d = await res.json();
        document.getElementById('out-gross').textContent = '₹' + Math.round(d.gross_monthly).toLocaleString('en-IN');
        document.getElementById('out-pf').textContent = '₹' + Math.round(d.pf_employee).toLocaleString('en-IN');
        document.getElementById('out-epf').textContent = '₹' + Math.round(d.pf_employer).toLocaleString('en-IN');
        document.getElementById('out-net').textContent = '₹' + Math.round(d.net_pay).toLocaleString('en-IN');
      }} catch (e) {{ console.error(e); }}
    }}
    runQuickCalc();
  </script>
</body>
</html>"""
