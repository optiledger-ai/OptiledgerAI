from fastapi import APIRouter, Depends, Request
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.core.dependencies import get_current_user

from app.models.user import User

from app.services.payroll_forecaster import (
    forecast_next_payroll,
    explain_payroll_forecast,
    forecast_confidence,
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
# EMPLOYEE COST FORECAST
# ============================================================

@router.get("/reports/payroll/forecast")
def payroll_forecast(
    request: Request,
    periods: int = 6,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    # --------------------------------------------------------
    # KEEP PERIODS WITHIN A SENSIBLE RANGE
    # --------------------------------------------------------

    periods = max(
        1,
        min(periods, 24),
    )

    # --------------------------------------------------------
    # GENERATE FORECAST
    # --------------------------------------------------------

    result = forecast_next_payroll(
        db=db,
        periods=periods,
    )

    # --------------------------------------------------------
    # EXPLANATION
    # --------------------------------------------------------

    explanation = explain_payroll_forecast(
        result
    )

    # --------------------------------------------------------
    # CONFIDENCE / DATA READINESS
    # --------------------------------------------------------

    confidence = forecast_confidence(
        result
    )

    # --------------------------------------------------------
    # RESPONSE
    # --------------------------------------------------------

    return templates.TemplateResponse(
        request=request,
        name="payroll_forecast.html",
        context={
            "request": request,

            "active_page": "reports",

            "current_user": current_user,

            "result": result,

            "explanation": explanation,

            "confidence": confidence,

            "periods": periods,
        },
    )
