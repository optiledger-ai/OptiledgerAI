from fastapi import FastAPI, Request, Depends
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

from sqlalchemy.orm import Session

from app.database.connection import get_db

from app.models.employee import Employee
from app.models.payroll import PayrollRun
from app.models.user import User

from app.core.dependencies import get_current_user

from app.routes.auth import router as auth_router
from app.routes.employee import router as employee_router
from app.routes.employee_pages import router as employee_page_router
from app.routes.employee_import import router as employee_import_router
from app.routes.template_download import router as template_router
from app.routes.compensation import router as compensation_router
from app.routes.compensation_pages import router as compensation_pages_router
from app.routes.payroll import router as payroll_router
from app.routes.payroll_pages import router as payroll_pages_router
from app.routes.reports_pages import router as reports_pages_router
from app.routes.statutory_deductions import router as statutory_deductions_router
from app.routes.paye_reports import router as paye_reports_router
from app.routes import pension_reports
from app.routes.nhf_reports import router as nhf_reports_router
from app.routes import nhis_reports
from app.routes.tax_reconciliation import router as tax_reconciliation_router
from app.routes.filing_exports import router as filing_exports_router
from app.routes.payroll_anomalies import router as payroll_anomalies_router
from app.routes.payroll_forecast import router as payroll_forecast_router
from app.routes.payroll_variance import (
    router as payroll_variance_router
)
from app.routes.payroll_questions import (
    router as payroll_questions_router
)
from app.routes.ai_insights import (
    router as ai_insights_router
)

# ============================================================
# APPLICATION
# ============================================================

app = FastAPI(
    title="OptiLedger AI",
    version="1.0.0",
    debug=True
)


# ============================================================
# TEMPLATES
# ============================================================

templates = Jinja2Templates(
    directory="app/templates"
)


# ============================================================
# STATIC FILES
# ============================================================

app.mount(
    "/static",
    StaticFiles(directory="app/static"),
    name="static"
)


# ============================================================
# API ROUTERS
# ============================================================

# Authentication
app.include_router(
    auth_router
)


# Employee management
app.include_router(
    employee_router
)

app.include_router(
    employee_page_router
)

app.include_router(
    employee_import_router
)


# Compensation
app.include_router(
    compensation_router
)

app.include_router(
    compensation_pages_router
)


# Template downloads
app.include_router(
    template_router
)


# Payroll API
app.include_router(
    payroll_router
)


# Payroll browser pages
app.include_router(
    payroll_pages_router
)

app.include_router(
    statutory_deductions_router
)

app.include_router(
    reports_pages_router
)

app.include_router(
    paye_reports_router
)

app.include_router(
    pension_reports.router
)

app.include_router(nhf_reports_router)

app.include_router(nhis_reports.router)

app.include_router(tax_reconciliation_router)

app.include_router(filing_exports_router)

app.include_router(
    payroll_anomalies_router
)

app.include_router(payroll_forecast_router)

app.include_router(
    payroll_variance_router
)

app.include_router(
    payroll_questions_router
)

app.include_router(
    ai_insights_router
)

# ============================================================
# HOME
# ============================================================

@app.get("/")
def home():
    return {
        "message": "Welcome to OptiLedger AI"
    }


# ============================================================
# LOGIN PAGE
# ============================================================

@app.get(
    "/login",
    response_class=HTMLResponse
)
def login_page(
    request: Request
):
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={
            "request": request
        }
    )


# ============================================================
# DASHBOARD
# ============================================================

from sqlalchemy.orm import Session
from app.database.connection import get_db
from app.models.employee import Employee
from app.models.payroll import PayrollRun
from app.core.dependencies import get_current_user
from app.models.user import User


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    # ---------------------------------------------
    # Total active employees
    # ---------------------------------------------

    total_employees = (
        db.query(Employee)
        .filter(Employee.is_active == True)
        .count()
    )

    # ---------------------------------------------
    # Latest payroll run
    # ---------------------------------------------

    latest_payroll = (
        db.query(PayrollRun)
        .order_by(
            PayrollRun.period_year.desc(),
            PayrollRun.period_month.desc()
        )
        .first()
    )

    # ---------------------------------------------
    # Payroll figures
    # ---------------------------------------------

    if latest_payroll:

        monthly_payroll = float(
            latest_payroll.total_gross or 0
        )

        paye_due = float(
            latest_payroll.total_paye or 0
        )

    else:

        monthly_payroll = 0
        paye_due = 0

    # ---------------------------------------------
    # Payroll workflow status
    #
    # This is NOT regulatory compliance.
    # It simply reflects where the latest payroll
    # is in the Draft -> Approved -> Processed
    # workflow.
    # ---------------------------------------------

    if latest_payroll:

        payroll_status = (
            latest_payroll.status or "draft"
        ).lower()

        if payroll_status == "processed":
            payroll_completion = 100

        elif payroll_status == "approved":
            payroll_completion = 75

        elif payroll_status == "validated":
            payroll_completion = 50

        elif payroll_status == "draft":
            payroll_completion = 25

        else:
            payroll_completion = 0

    else:

        payroll_status = None
        payroll_completion = 0

    # ---------------------------------------------
    # Dashboard
    # ---------------------------------------------

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "request": request,
            "active_page": "dashboard",
            "current_user": current_user,

            "total_employees": total_employees,

            "monthly_payroll": monthly_payroll,

            "paye_due": paye_due,

            "latest_payroll": latest_payroll,

            "payroll_status": payroll_status,

            "payroll_completion": payroll_completion,
        }
    )