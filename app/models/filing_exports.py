from fastapi import APIRouter, Depends, Request
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.core.dependencies import get_current_user

from app.models.user import User
from app.models.payroll import PayrollRun


# ============================================================
# ROUTER
# ============================================================

router = APIRouter()


# ============================================================
# TEMPLATES
# ============================================================

templates = Jinja2Templates(
    directory="app/templates"
)


# ============================================================
# FILING & EXPORT CENTRE
# ============================================================

@router.get("/reports/filing-exports")
def filing_exports(
    request: Request,
    payroll_run_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    # --------------------------------------------------------
    # Retrieve payroll runs
    # --------------------------------------------------------

    payroll_runs = (
        db.query(PayrollRun)
        .order_by(
            PayrollRun.period_year.desc(),
            PayrollRun.period_month.desc()
        )
        .all()
    )

    # --------------------------------------------------------
    # Determine selected payroll
    # --------------------------------------------------------

    selected_payroll = None

    if payroll_run_id is not None:

        selected_payroll = (
            db.query(PayrollRun)
            .filter(
                PayrollRun.id == payroll_run_id
            )
            .first()
        )

    # --------------------------------------------------------
    # Fall back to latest payroll
    # --------------------------------------------------------

    if selected_payroll is None and payroll_runs:

        selected_payroll = payroll_runs[0]

    # --------------------------------------------------------
    # PAGE
    # --------------------------------------------------------

    return templates.TemplateResponse(
        request=request,
        name="filing_exports.html",
        context={
            "request": request,
            "active_page": "reports",
            "current_user": current_user,

            "payroll_runs": payroll_runs,
            "selected_payroll": selected_payroll,
        }
    )
