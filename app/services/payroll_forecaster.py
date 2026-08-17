from decimal import Decimal
from statistics import mean

from sqlalchemy.orm import Session

from app.models.payroll import PayrollRun


# ============================================================
# PAYROLL FORECASTER
# ============================================================
#
# Transparent baseline forecasting service.
#
# The forecast is based on recent historical payroll runs.
# It does NOT alter payroll calculations or statutory figures.
#
# Later, this service can be upgraded to a statistical/ML
# forecasting model without changing the route or dashboard.
# ============================================================


# ============================================================
# HELPERS
# ============================================================

def to_decimal(value):
    """
    Safely convert database numeric values to Decimal.
    """

    if value is None:
        return Decimal("0")

    if isinstance(value, Decimal):
        return value

    return Decimal(str(value))


def average(values):
    """
    Return the arithmetic average of a list of numeric values.
    """

    if not values:
        return Decimal("0")

    decimal_values = [
        to_decimal(value)
        for value in values
    ]

    return sum(decimal_values) / Decimal(
        str(len(decimal_values))
    )


def percentage_change(previous, current):
    """
    Calculate percentage movement from previous to current.
    """

    previous = to_decimal(previous)
    current = to_decimal(current)

    if previous == 0:
        if current == 0:
            return Decimal("0")

        return Decimal("100")

    return (
        (current - previous)
        / previous
        * Decimal("100")
    )


def round_money(value):
    """
    Round monetary values to two decimal places.
    """

    return to_decimal(value).quantize(
        Decimal("0.01")
    )


def round_percentage(value):
    """
    Round percentages to two decimal places.
    """

    return to_decimal(value).quantize(
        Decimal("0.01")
    )


# ============================================================
# GET HISTORICAL PAYROLL
# ============================================================

def get_historical_payroll(
    db: Session,
    periods: int = 6,
):
    """
    Retrieve the most recent payroll runs.

    The newest payroll is returned first.
    """

    periods = max(
        1,
        min(periods, 24),
    )

    return (
        db.query(PayrollRun)
        .order_by(
            PayrollRun.period_year.desc(),
            PayrollRun.period_month.desc(),
        )
        .limit(periods)
        .all()
    )


# ============================================================
# FORECAST NEXT PERIOD
# ============================================================

def forecast_next_payroll(
    db: Session,
    periods: int = 6,
):
    """
    Generate a transparent baseline forecast for the
    next payroll period.

    Forecast method:
        Average of recent historical payroll runs.

    Returns a dictionary suitable for a FastAPI route
    and Jinja2 template.
    """

    payroll_runs = get_historical_payroll(
        db=db,
        periods=periods,
    )

    # --------------------------------------------------------
    # NO DATA
    # --------------------------------------------------------

    if not payroll_runs:

        return {
            "available": False,
            "message": (
                "No historical payroll runs are "
                "available for forecasting."
            ),
            "historical_periods": 0,
            "forecast": {},
            "movements": {},
            "history": [],
        }

    # --------------------------------------------------------
    # HISTORICAL VALUES
    # --------------------------------------------------------

    employee_counts = [
        payroll.employee_count or 0
        for payroll in payroll_runs
    ]

    gross_values = [
        to_decimal(payroll.total_gross)
        for payroll in payroll_runs
    ]

    paye_values = [
        to_decimal(payroll.total_paye)
        for payroll in payroll_runs
    ]

    employee_pension_values = [
        to_decimal(
            payroll.total_employee_pension
        )
        for payroll in payroll_runs
    ]

    employer_pension_values = [
        to_decimal(
            payroll.total_employer_pension
        )
        for payroll in payroll_runs
    ]

    nhf_values = [
        to_decimal(payroll.total_nhf)
        for payroll in payroll_runs
    ]

    nhis_values = [
        to_decimal(payroll.total_nhis)
        for payroll in payroll_runs
    ]

    deductions_values = [
        to_decimal(payroll.total_deductions)
        for payroll in payroll_runs
    ]

    net_values = [
        to_decimal(payroll.total_net)
        for payroll in payroll_runs
    ]

    # --------------------------------------------------------
    # FORECAST
    # --------------------------------------------------------

    forecast_employee_count = round(
        mean(employee_counts)
    )

    forecast_gross = average(
        gross_values
    )

    forecast_paye = average(
        paye_values
    )

    forecast_employee_pension = average(
        employee_pension_values
    )

    forecast_employer_pension = average(
        employer_pension_values
    )

    forecast_nhf = average(
        nhf_values
    )

    forecast_nhis = average(
        nhis_values
    )

    forecast_deductions = average(
        deductions_values
    )

    forecast_net = average(
        net_values
    )

    # --------------------------------------------------------
    # LATEST PAYROLL
    # --------------------------------------------------------

    latest = payroll_runs[0]

    latest_gross = to_decimal(
        latest.total_gross
    )

    latest_paye = to_decimal(
        latest.total_paye
    )

    latest_deductions = to_decimal(
        latest.total_deductions
    )

    latest_net = to_decimal(
        latest.total_net
    )

    # --------------------------------------------------------
    # FORECAST MOVEMENT
    # --------------------------------------------------------

    gross_movement = percentage_change(
        latest_gross,
        forecast_gross,
    )

    paye_movement = percentage_change(
        latest_paye,
        forecast_paye,
    )

    deductions_movement = percentage_change(
        latest_deductions,
        forecast_deductions,
    )

    net_movement = percentage_change(
        latest_net,
        forecast_net,
    )

    # --------------------------------------------------------
    # NEXT PERIOD
    # --------------------------------------------------------

    next_month = latest.period_month + 1
    next_year = latest.period_year

    if next_month > 12:

        next_month = 1
        next_year += 1

    # --------------------------------------------------------
    # HISTORY FOR DASHBOARD
    # --------------------------------------------------------

    history = []

    for payroll in reversed(
        payroll_runs
    ):

        history.append(
            {
                "id": payroll.id,

                "period_year":
                    payroll.period_year,

                "period_month":
                    payroll.period_month,

                "period_label":
                    (
                        f"{payroll.period_month:02d}/"
                        f"{payroll.period_year}"
                    ),

                "employee_count":
                    payroll.employee_count or 0,

                "gross":
                    round_money(
                        payroll.total_gross
                    ),

                "paye":
                    round_money(
                        payroll.total_paye
                    ),

                "employee_pension":
                    round_money(
                        payroll.total_employee_pension
                    ),

                "employer_pension":
                    round_money(
                        payroll.total_employer_pension
                    ),

                "nhf":
                    round_money(
                        payroll.total_nhf
                    ),

                "nhis":
                    round_money(
                        payroll.total_nhis
                    ),

                "deductions":
                    round_money(
                        payroll.total_deductions
                    ),

                "net":
                    round_money(
                        payroll.total_net
                    ),
            }
        )

    # --------------------------------------------------------
    # RETURN RESULT
    # --------------------------------------------------------

    return {

        "available": True,

        "message": (
            "Forecast generated from the "
            f"latest {len(payroll_runs)} payroll runs."
        ),

        "historical_periods":
            len(payroll_runs),

        "latest_payroll": {
            "id":
                latest.id,

            "period_year":
                latest.period_year,

            "period_month":
                latest.period_month,

            "period_label":
                (
                    f"{latest.period_month:02d}/"
                    f"{latest.period_year}"
                ),
        },

        "next_period": {
            "period_year":
                next_year,

            "period_month":
                next_month,

            "period_label":
                (
                    f"{next_month:02d}/"
                    f"{next_year}"
                ),
        },

        "forecast": {

            "employee_count":
                forecast_employee_count,

            "gross":
                round_money(
                    forecast_gross
                ),

            "paye":
                round_money(
                    forecast_paye
                ),

            "employee_pension":
                round_money(
                    forecast_employee_pension
                ),

            "employer_pension":
                round_money(
                    forecast_employer_pension
                ),

            "nhf":
                round_money(
                    forecast_nhf
                ),

            "nhis":
                round_money(
                    forecast_nhis
                ),

            "deductions":
                round_money(
                    forecast_deductions
                ),

            "net":
                round_money(
                    forecast_net
                ),
        },

        "movements": {

            "gross":
                round_percentage(
                    gross_movement
                ),

            "paye":
                round_percentage(
                    paye_movement
                ),

            "deductions":
                round_percentage(
                    deductions_movement
                ),

            "net":
                round_percentage(
                    net_movement
                ),
        },

        "history":
            history,
    }


# ============================================================
# FORECAST EXPLANATION
# ============================================================

def explain_payroll_forecast(
    forecast_result: dict,
):
    """
    Produce a plain-English explanation of the forecast.

    This is deliberately rule-based and explainable.
    """

    if not forecast_result.get(
        "available"
    ):

        return (
            "A forecast cannot be generated because "
            "there is insufficient payroll history."
        )

    forecast = forecast_result[
        "forecast"
    ]

    movements = forecast_result[
        "movements"
    ]

    next_period = forecast_result[
        "next_period"
    ]

    gross_change = movements[
        "gross"
    ]

    paye_change = movements[
        "paye"
    ]

    deductions_change = movements[
        "deductions"
    ]

    net_change = movements[
        "net"
    ]

    explanations = []

    # --------------------------------------------------------
    # GROSS
    # --------------------------------------------------------

    if gross_change > 5:

        explanations.append(
            (
                "Forecast gross payroll is "
                f"{gross_change:.2f}% above the latest "
                "payroll."
            )
        )

    elif gross_change < -5:

        explanations.append(
            (
                "Forecast gross payroll is "
                f"{abs(gross_change):.2f}% below the latest "
                "payroll."
            )
        )

    else:

        explanations.append(
            (
                "Forecast gross payroll is broadly "
                "stable compared with the latest payroll."
            )
        )

    # --------------------------------------------------------
    # PAYE
    # --------------------------------------------------------

    if paye_change > 10:

        explanations.append(
            (
                f"PAYE is forecast to increase by "
                f"{paye_change:.2f}%. "
                "Review employee salary movements and "
                "taxable-income changes."
            )
        )

    elif paye_change < -10:

        explanations.append(
            (
                f"PAYE is forecast to decrease by "
                f"{abs(paye_change):.2f}%. "
                "Review payroll composition and "
                "taxable-income changes."
            )
        )

    else:

        explanations.append(
            "PAYE is forecast to remain relatively stable."
        )

    # --------------------------------------------------------
    # DEDUCTIONS
    # --------------------------------------------------------

    if deductions_change > 10:

        explanations.append(
            (
                "Total deductions are expected to increase "
                "materially and should be reviewed before "
                "payroll approval."
            )
        )

    elif deductions_change < -10:

        explanations.append(
            (
                "Total deductions are expected to decline "
                "materially compared with the latest payroll."
            )
        )

    # --------------------------------------------------------
    # NET PAYROLL
    # --------------------------------------------------------

    if net_change > 5:

        explanations.append(
            (
                "Forecast net payroll is higher than the "
                "latest payroll."
            )
        )

    elif net_change < -5:

        explanations.append(
            (
                "Forecast net payroll is lower than the "
                "latest payroll."
            )
        )

    # --------------------------------------------------------
    # FINAL EXPLANATION
    # --------------------------------------------------------

    return (
        f"Forecast for {next_period['period_label']}: "
        f"approximately "
        f"{forecast['employee_count']} employees. "
        + " ".join(explanations)
    )


# ============================================================
# FORECAST STATUS
# ============================================================

def forecast_confidence(
    forecast_result: dict,
):
    """
    Provide a simple confidence indicator based on the
    amount of historical payroll data available.

    This is not a statistical confidence interval.
    It is an explainable data-readiness indicator.
    """

    periods = forecast_result.get(
        "historical_periods",
        0,
    )

    if periods >= 6:

        return {
            "level": "high",
            "label": "High",
            "message": (
                "Forecast is supported by six or more "
                "historical payroll periods."
            ),
        }

    if periods >= 3:

        return {
            "level": "medium",
            "label": "Medium",
            "message": (
                "Forecast is based on at least three "
                "historical payroll periods. "
                "Additional history will improve reliability."
            ),
        }

    return {
        "level": "low",
        "label": "Low",
        "message": (
            "Limited payroll history is available. "
            "Use this forecast as an indicative estimate."
        ),
    }
