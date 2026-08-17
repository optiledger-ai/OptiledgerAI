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

from app.services.payroll_explanation import (
    explain_anomalies,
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
# PAYROLL ANOMALY REPORT
# ============================================================

@router.get("/reports/payroll/anomalies")
def payroll_anomalies(
    request: Request,
    payroll_run_id: int | None = None,
    threshold: float = 20.0,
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
                PayrollRun.id
                == payroll_run_id
            )
            .first()
        )

    if (
        selected_payroll is None
        and payroll_runs
    ):

        selected_payroll = payroll_runs[0]

    # --------------------------------------------------------
    # DEFAULT RESULT
    # --------------------------------------------------------

    result = {
        "payroll_run_id": None,
        "period_year": None,
        "period_month": None,
        "previous_payroll_run_id": None,

        "threshold": Decimal(
            str(threshold)
        ),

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
        "explanations": [],
    }

    # --------------------------------------------------------
    # RUN DETECTOR
    # --------------------------------------------------------

    if selected_payroll is not None:

        # Keep threshold within a sensible range.
        threshold = max(
            1.0,
            min(
                threshold,
                100.0,
            ),
        )

        result = detect_payroll_anomalies(
            db=db,
            payroll_run_id=selected_payroll.id,
            threshold=Decimal(
                str(threshold)
            ),
        )

        # ----------------------------------------------------
        # EXPLAIN ANOMALIES
        # ----------------------------------------------------

        result["explanations"] = explain_anomalies(
            result.get(
                "anomalies",
                [],
            )
        )

    # --------------------------------------------------------
    # SORT ANOMALIES
    # --------------------------------------------------------

    severity_order = {
        "high": 1,
        "medium": 2,
        "low": 3,
    }

    result["anomalies"] = sorted(
        result.get(
            "anomalies",
            [],
        ),
        key=lambda anomaly: (
            severity_order.get(
                anomaly.get(
                    "severity"
                ),
                99,
            ),
            anomaly.get(
                "employee_name",
                "",
            ),
        ),
    )

    # --------------------------------------------------------
    # EXPLANATIONS
    # --------------------------------------------------------

    result["explanations"] = sorted(
        result.get(
            "explanations",
            [],
        ),
        key=lambda explanation: (
            severity_order.get(
                explanation.get(
                    "severity"
                ),
                99,
            ),
            explanation.get(
                "employee_name",
                "",
            ),
        ),
    )

    # --------------------------------------------------------
    # RESPONSE
    # --------------------------------------------------------

    return templates.TemplateResponse(
        request=request,
        name="payroll_anomalies.html",
        context={
            "request": request,

            "active_page": "reports",

            "current_user": current_user,

            "payroll_runs": payroll_runs,

            "selected_payroll": (
                selected_payroll
            ),

            "result": result,

            "threshold": threshold,
        },
    )
