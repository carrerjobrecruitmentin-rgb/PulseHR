from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from app.config import BASE_DIR, DATA_DIR, get_settings
from app.database import Base, SessionLocal, engine, get_db
from app.models import AttendanceLog, Employee, PayrollRun, Payslip
from app.routers import attendance, auth, employees, payroll
from app.seed import seed_initial_data
from app.services.qr_wifi import get_client_ip, get_local_lan_ip
from app.services.seo import build_robots_txt, build_seo_landing_html, build_sitemap_xml

settings = get_settings()
FRONTEND_DIST = BASE_DIR / "frontend" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.app_name,
    description=(
        "Python HRMS with React UI, QR Code + Wi-Fi (maze 5g) Attendance Policy, "
        "CTC & PF Payroll Calculation, SEO Optimization, and DBeaver SQLite/PostgreSQL support."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Routers
app.include_router(auth.router)
app.include_router(employees.router)
app.include_router(attendance.router)
app.include_router(payroll.router)


# --- SEO Routes ---
@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def seo_landing_page(request: Request):
    return HTMLResponse(content=build_seo_landing_html(request))


@app.get("/robots.txt", response_class=PlainTextResponse, include_in_schema=False)
def robots_txt(request: Request):
    return PlainTextResponse(content=build_robots_txt(request))


@app.get("/sitemap.xml", include_in_schema=False)
def sitemap_xml(request: Request):
    return Response(content=build_sitemap_xml(request), media_type="application/xml")


# --- Health & DBeaver Database Info ---
@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "PulseHR Python HRMS"}


@app.get("/api/system/db-info")
def database_info(request: Request, db: Session = Depends(get_db)):
    is_sqlite = settings.database_url.startswith("sqlite")
    sqlite_path = str((DATA_DIR / "hrms.db").resolve()) if is_sqlite else None
    return {
        "engine": "SQLite" if is_sqlite else "PostgreSQL / External SQL",
        "dbeaver_driver": "SQLite" if is_sqlite else "PostgreSQL",
        "sqlite_file_path": sqlite_path,
        "schema_reference": str((BASE_DIR / "db" / "schema.sql").resolve()),
        "lan_ip": get_local_lan_ip(),
        "caller_ip": get_client_ip(request),
        "counts": {
            "employees": db.query(Employee).count(),
            "attendance_logs": db.query(AttendanceLog).count(),
            "payroll_runs": db.query(PayrollRun).count(),
            "payslips": db.query(Payslip).count(),
        },
    }


@app.get("/scan", include_in_schema=False)
def scan_redirect(request: Request):
    query = request.url.query
    target = f"/app/scan?{query}" if query else "/app/scan"
    return RedirectResponse(url=target)


# --- Serve React SPA (built into frontend/dist) ---
if (FRONTEND_DIST / "assets").exists():
    app.mount("/app/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="app-assets")
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="root-assets")


@app.get("/app", include_in_schema=False)
@app.get("/app/{full_path:path}", include_in_schema=False)
def serve_react_app(full_path: str = ""):
    index_file = FRONTEND_DIST / "index.html"
    if not index_file.exists():
        return HTMLResponse(
            content=(
                "<h2>React frontend not built yet</h2>"
                "<p>Run <code>cd frontend && npm install && npm run build</code> "
                "or start the Vite dev server on port 5173.</p>"
            ),
            status_code=503,
        )
    if full_path:
        candidate = (FRONTEND_DIST / full_path).resolve()
        if candidate.is_file() and FRONTEND_DIST.resolve() in candidate.parents:
            return FileResponse(str(candidate))
    return FileResponse(str(index_file))
