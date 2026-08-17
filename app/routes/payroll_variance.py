from fastapi import APIRouter, Depends, Request
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.core.dependencies import get_current_user

from app.models.user import User
from app.models.payroll import PayrollRun

from app.services.payroll_variance_explainer import (
    explain_payroll_variance,
)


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
# PAYROLL VARIANCE REPORT
# ============================================================

@router.get("/reports/payroll/variance")
def payroll_variance(
    request: Request,
    payroll_run_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    # --------------------------------------------------------
    # GET PAYROLL RUNS
    # --------------------------------------------------------

    payroll_runs = (
        db.query(PayrollRun)
        .order_by(
            PayrollRun.period_year.desc(),
            PayrollRun.period_month.desc(),
        )
        .all()
    )

    # --------------------------------------------------------
    # SELECT PAYROLL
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

    # Default to latest payroll
    if (
        selected_payroll is None
        and payroll_runs
    ):
        selected_payroll = payroll_runs[0]

    # --------------------------------------------------------
    # DEFAULT RESULT
    # --------------------------------------------------------

    result = {
        "available": False,
        "message": (
            "Select a payroll run with a preceding "
            "payroll period to analyse variance."
        ),
        "drivers": [],
        "statutory": [],
        "statutory_insights": [],
    }

    # --------------------------------------------------------
    # ANALYSE
    # --------------------------------------------------------

    if selected_payroll is not None:

        result = explain_payroll_variance(
            db=db,
            payroll_run_id=selected_payroll.id,
        )

    # --------------------------------------------------------
    # RESPONSE
    # --------------------------------------------------------

    return templates.TemplateResponse(
        request=request,
        name="payroll_variance.html",
        context={
            "request": request,

            "active_page": "reports",

            "current_user": current_user,

            "payroll_runs": payroll_runs,

            "selected_payroll": selected_payroll,

            "result": result,
        },
    )
