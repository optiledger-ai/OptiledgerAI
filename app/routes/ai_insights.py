from decimal import Decimal

from fastapi import APIRouter, Depends, Request
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.core.dependencies import get_current_user

from app.models.user import User
from app.models.payroll import PayrollRun

from app.services.payroll_anomaly_detector import (
    detect_payroll_anomalies,
)

from app.services.payroll_variance_explainer import (
    explain_payroll_variance,
)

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
# AI INSIGHTS HUB
# ============================================================

@router.get("/reports/ai-insights")
def ai_insights(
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

    if (
        selected_payroll is None
        and payroll_runs
    ):
        selected_payroll = payroll_runs[0]

    # --------------------------------------------------------
    # DEFAULT AI HUB DATA
    # --------------------------------------------------------

    anomaly_result = {
        "total_anomalies": 0,
        "high_count": 0,
        "medium_count": 0,
        "low_count": 0,
        "salary_movement_count": 0,
        "paye_anomaly_count": 0,
        "deduction_anomaly_count": 0,
        "net_salary_movement_count": 0,
        "new_employee_count": 0,
        "anomalies": [],
    }

    variance_result = {
        "available": False,
        "message": (
            "Variance analysis is not available."
        ),
        "drivers": [],
        "statutory": [],
        "explanation": "",
    }

    forecast_result = {
        "available": False,
        "message": (
            "Forecast is not available."
        ),
        "forecast": {},
        "movements": {},
        "history": [],
        "historical_periods": 0,
    }

    forecast_explanation = ""
    forecast_confidence_result = {
        "level": "low",
        "label": "Low",
        "message": (
            "Insufficient historical payroll data."
        ),
    }

    # --------------------------------------------------------
    # RUN AI SERVICES
    # --------------------------------------------------------

    if selected_payroll is not None:

        # ====================================================
        # ANOMALY DETECTION
        # ====================================================

        anomaly_result = detect_payroll_anomalies(
            db=db,
            payroll_run_id=selected_payroll.id,
            threshold=Decimal("20"),
        )

        # ====================================================
        # VARIANCE ANALYSIS
        # ====================================================

        variance_result = explain_payroll_variance(
            db=db,
            payroll_run_id=selected_payroll.id,
        )

        # ====================================================
        # FORECAST
        # ====================================================

        forecast_result = forecast_next_payroll(
            db=db,
            periods=6,
        )

        if forecast_result.get("available"):

            forecast_explanation = (
                explain_payroll_forecast(
                    forecast_result
                )
            )

            forecast_confidence_result = (
                forecast_confidence(
                    forecast_result
                )
            )

    # --------------------------------------------------------
    # OVERALL AI STATUS
    # --------------------------------------------------------

    high_count = anomaly_result.get(
        "high_count",
        0,
    )

    medium_count = anomaly_result.get(
        "medium_count",
        0,
    )

    total_anomalies = anomaly_result.get(
        "total_anomalies",
        0,
    )

    if high_count > 0:

        ai_status = {
            "label": "Attention Required",
            "class": "danger",
            "icon": "bi-exclamation-octagon",
            "message": (
                f"{high_count} high-priority payroll "
                "anomaly/anomalies require review."
            ),
        }

    elif medium_count > 0:

        ai_status = {
            "label": "Review Recommended",
            "class": "warning",
            "icon": "bi-exclamation-triangle",
            "message": (
                f"{medium_count} medium-priority payroll "
                "anomaly/anomalies were detected."
            ),
        }

    elif total_anomalies > 0:

        ai_status = {
            "label": "Monitor",
            "class": "info",
            "icon": "bi-info-circle",
            "message": (
                f"{total_anomalies} low-priority "
                "anomaly/anomalies were detected."
            ),
        }

    else:

        ai_status = {
            "label": "No Significant Issues",
            "class": "success",
            "icon": "bi-check-circle",
            "message": (
                "No significant payroll anomalies "
                "were detected at the current threshold."
            ),
        }

    # --------------------------------------------------------
    # TOP VARIANCE DRIVER
    # --------------------------------------------------------

    top_driver = None

    if variance_result.get("available"):

        drivers = variance_result.get(
            "drivers",
            [],
        )

        if drivers:

            top_driver = max(
                drivers,
                key=lambda item: abs(
                    float(
                        item.get("amount", 0)
                    )
                ),
            )

    # --------------------------------------------------------
    # RESPONSE
    # --------------------------------------------------------

    return templates.TemplateResponse(
        request=request,
        name="ai_insights.html",
        context={
            "request": request,

            "active_page": "reports",

            "current_user": current_user,

            "payroll_runs": payroll_runs,

            "selected_payroll": selected_payroll,

            "anomaly_result": anomaly_result,

            "variance_result": variance_result,

            "forecast_result": forecast_result,

            "forecast_explanation":
                forecast_explanation,

            "forecast_confidence":
                forecast_confidence_result,

            "ai_status":
                ai_status,

            "top_driver":
                top_driver,
        },
    )