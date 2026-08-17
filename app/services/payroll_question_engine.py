import re
from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session

from app.models.payroll import PayrollRun, PayrollItem
from app.models.employee import Employee

from app.services.payroll_forecaster import (
    forecast_next_payroll,
    explain_payroll_forecast,
)

from app.services.payroll_variance_explainer import (
    explain_payroll_variance,
)


# ============================================================
# HELPERS
# ============================================================

def to_decimal(value) -> Decimal:
    """
    Safely convert numeric values to Decimal.
    """

    if value is None:
        return Decimal("0")

    if isinstance(value, Decimal):
        return value

    return Decimal(str(value))


def money(value) -> str:
    """
    Format money without a currency symbol.
    """

    return f"{to_decimal(value):,.2f}"


def percentage(value) -> str:
    """
    Format percentage.
    """

    return f"{float(value):,.2f}%"


def percentage_change(
    previous: Decimal,
    current: Decimal,
) -> Decimal:
    """
    Calculate percentage change from previous to current.
    """

    previous = to_decimal(previous)
    current = to_decimal(current)

    if previous == 0:

        if current == 0:
            return Decimal("0")

        return Decimal("100")

    return (
        (current - previous)
        / abs(previous)
        * Decimal("100")
    )


def period_label(payroll: PayrollRun) -> str:
    """
    Return payroll period as MM/YYYY.
    """

    return (
        f"{payroll.period_month:02d}/"
        f"{payroll.period_year}"
    )


def get_latest_payroll(
    db: Session,
) -> PayrollRun | None:
    """
    Return the latest payroll run.
    """

    return (
        db.query(PayrollRun)
        .order_by(
            PayrollRun.period_year.desc(),
            PayrollRun.period_month.desc(),
        )
        .first()
    )


def get_previous_payroll(
    db: Session,
    payroll: PayrollRun,
) -> PayrollRun | None:
    """
    Return the payroll immediately preceding
    the selected payroll.
    """

    return (
        db.query(PayrollRun)
        .filter(
            (
                PayrollRun.period_year
                < payroll.period_year
            )
            |
            (
                (
                    PayrollRun.period_year
                    == payroll.period_year
                )
                &
                (
                    PayrollRun.period_month
                    < payroll.period_month
                )
            )
        )
        .order_by(
            PayrollRun.period_year.desc(),
            PayrollRun.period_month.desc(),
        )
        .first()
    )


# ============================================================
# PAYROLL TOTALS
# ============================================================

def payroll_summary(
    payroll: PayrollRun,
) -> dict[str, Any]:

    return {
        "period": period_label(payroll),

        "employees": (
            payroll.employee_count or 0
        ),

        "gross": to_decimal(
            payroll.total_gross
        ),

        "paye": to_decimal(
            payroll.total_paye
        ),

        "employee_pension": to_decimal(
            payroll.total_employee_pension
        ),

        "employer_pension": to_decimal(
            payroll.total_employer_pension
        ),

        "nhf": to_decimal(
            payroll.total_nhf
        ),

        "nhis": to_decimal(
            payroll.total_nhis
        ),

        "deductions": to_decimal(
            payroll.total_deductions
        ),

        "net": to_decimal(
            payroll.total_net
        ),
    }


# ============================================================
# EMPLOYEE SEARCH
# ============================================================

def find_employee(
    db: Session,
    question: str,
) -> Employee | None:
    """
    Try to identify an employee from the question.

    Supports staff number and employee name.
    """

    normalized = question.lower()

    employees = (
        db.query(Employee)
        .filter(
            Employee.is_active == True
        )
        .all()
    )

    # --------------------------------------------------------
    # STAFF NUMBER
    # --------------------------------------------------------

    for employee in employees:

        if (
            employee.staff_no
            and employee.staff_no.lower()
            in normalized
        ):

            return employee

    # --------------------------------------------------------
    # FULL NAME
    # --------------------------------------------------------

    for employee in employees:

        full_name = (
            f"{employee.first_name or ''} "
            f"{employee.last_name or ''}"
        ).strip().lower()

        if (
            full_name
            and full_name in normalized
        ):

            return employee

    # --------------------------------------------------------
    # PARTIAL FIRST / LAST NAME
    # --------------------------------------------------------

    for employee in employees:

        first = (
            employee.first_name
            or ""
        ).lower()

        last = (
            employee.last_name
            or ""
        ).lower()

        if (
            len(first) >= 3
            and first in normalized
        ):

            return employee

        if (
            len(last) >= 3
            and last in normalized
        ):

            return employee

    return None


# ============================================================
# EMPLOYEE PAYROLL DETAIL
# ============================================================

def employee_latest_payroll(
    db: Session,
    employee_id: int,
) -> dict[str, Any] | None:

    row = (
        db.query(
            PayrollItem,
            PayrollRun,
        )
        .join(
            PayrollRun,
            PayrollRun.id
            == PayrollItem.payroll_run_id,
        )
        .filter(
            PayrollItem.employee_id
            == employee_id,
        )
        .order_by(
            PayrollRun.period_year.desc(),
            PayrollRun.period_month.desc(),
        )
        .first()
    )

    if row is None:
        return None

    item, payroll = row

    employee = (
        db.query(Employee)
        .filter(
            Employee.id == employee_id
        )
        .first()
    )

    if employee is None:
        return None

    return {
        "employee": (
            f"{employee.first_name} "
            f"{employee.last_name}"
        ),

        "staff_no":
            employee.staff_no,

        "period":
            period_label(payroll),

        "basic":
            to_decimal(item.basic_salary),

        "gross":
            to_decimal(item.gross_salary),

        "taxable_income":
            to_decimal(item.taxable_income),

        "paye":
            to_decimal(item.paye),

        "employee_pension":
            to_decimal(item.employee_pension),

        "employer_pension":
            to_decimal(item.employer_pension),

        "nhf":
            to_decimal(item.nhf),

        "nhis":
            to_decimal(item.nhis),

        "deductions":
            to_decimal(item.total_deductions),

        "net":
            to_decimal(item.net_salary),
    }


# ============================================================
# LARGEST SALARY MOVEMENTS
# ============================================================

def largest_salary_movements(
    db: Session,
    limit: int = 5,
) -> list[dict[str, Any]]:

    latest = get_latest_payroll(db)

    if latest is None:
        return []

    previous = get_previous_payroll(
        db,
        latest,
    )

    if previous is None:
        return []

    current_rows = (
        db.query(
            PayrollItem,
            Employee,
        )
        .join(
            Employee,
            Employee.id
            == PayrollItem.employee_id,
        )
        .filter(
            PayrollItem.payroll_run_id
            == latest.id,
        )
        .all()
    )

    previous_map = {
        item.employee_id: item
        for item in (
            db.query(PayrollItem)
            .filter(
                PayrollItem.payroll_run_id
                == previous.id
            )
            .all()
        )
    }

    movements = []

    for current_item, employee in current_rows:

        previous_item = previous_map.get(
            employee.id
        )

        if previous_item is None:
            continue

        previous_gross = to_decimal(
            previous_item.gross_salary
        )

        current_gross = to_decimal(
            current_item.gross_salary
        )

        change = (
            current_gross
            - previous_gross
        )

        if previous_gross == 0:

            if current_gross == 0:
                change_percent = Decimal("0")
            else:
                change_percent = Decimal("100")

        else:

            change_percent = (
                change
                / abs(previous_gross)
                * Decimal("100")
            )

        movements.append(
            {
                "employee":
                    (
                        f"{employee.first_name} "
                        f"{employee.last_name}"
                    ),

                "staff_no":
                    employee.staff_no,

                "previous":
                    previous_gross,

                "current":
                    current_gross,

                "change":
                    change,

                "change_percent":
                    change_percent,
            }
        )

    movements.sort(
        key=lambda item: abs(
            item["change"]
        ),
        reverse=True,
    )

    return movements[:limit]


# ============================================================
# QUESTION INTENT
# ============================================================

def classify_question(
    question: str,
) -> str:

    q = question.lower().strip()

    # --------------------------------------------------------
    # FORECAST
    # --------------------------------------------------------

    if any(
        phrase in q
        for phrase in [
            "forecast",
            "project",
            "predict",
            "next month",
            "next payroll",
            "future payroll",
        ]
    ):
        return "forecast"

    # --------------------------------------------------------
    # VARIANCE
    # --------------------------------------------------------

    if any(
        phrase in q
        for phrase in [
            "why did payroll",
            "why has payroll",
            "why is payroll",
            "payroll increase",
            "payroll increased",
            "payroll decreased",
            "payroll variance",
            "what caused payroll",
            "explain payroll",
        ]
    ):
        return "variance"

    # --------------------------------------------------------
    # SALARY MOVEMENTS
    # --------------------------------------------------------

    if any(
        phrase in q
        for phrase in [
            "salary increase",
            "salary increases",
            "salary decrease",
            "salary decreases",
            "salary movement",
            "salary movements",
            "largest salary",
            "salary changes",
            "pay rise",
            "pay rises",
            "pay increase",
            "pay increases",
        ]
    ):
        return "salary_movements"

    # --------------------------------------------------------
    # PAYE
    # --------------------------------------------------------

    if any(
        phrase in q
        for phrase in [
            "paye",
            "pay as you earn",
            "income tax",
        ]
    ):
        return "paye"

    # --------------------------------------------------------
    # PENSION
    # --------------------------------------------------------

    if "pension" in q:
        return "pension"

    # --------------------------------------------------------
    # NHF
    # --------------------------------------------------------

    if (
        "nhf" in q
        or "housing fund" in q
    ):
        return "nhf"

    # --------------------------------------------------------
    # NHIS
    # --------------------------------------------------------

    if (
        "nhis" in q
        or "health insurance" in q
    ):
        return "nhis"

    # --------------------------------------------------------
    # EMPLOYEE COUNT
    # --------------------------------------------------------

    if any(
        phrase in q
        for phrase in [
            "how many employees",
            "employee count",
            "headcount",
            "number of employees",
        ]
    ):
        return "headcount"

    # --------------------------------------------------------
    # EMPLOYEE-SPECIFIC QUESTIONS
    # --------------------------------------------------------

    if any(
        phrase in q
        for phrase in [
            "salary of",
            "paye of",
            "net salary of",
            "payroll for",
            "how much does",
            "how much is",
        ]
    ):
        return "employee"

    # --------------------------------------------------------
    # SUMMARY
    # --------------------------------------------------------

    if any(
        phrase in q
        for phrase in [
            "payroll",
            "gross pay",
            "gross payroll",
            "net payroll",
            "total deductions",
            "latest payroll",
        ]
    ):
        return "summary"

    return "unknown"


# ============================================================
# ANSWER - SUMMARY
# ============================================================

def answer_summary(
    db: Session,
) -> dict[str, Any]:

    latest = get_latest_payroll(db)

    if latest is None:

        return {
            "success": False,
            "intent": "summary",
            "answer": (
                "There is no payroll data available yet."
            ),
        }

    summary = payroll_summary(
        latest
    )

    answer = (
        f"The latest payroll is for "
        f"{summary['period']}. "
        f"There are {summary['employees']} employees. "
        f"Gross payroll is "
        f"{money(summary['gross'])}, "
        f"PAYE is "
        f"{money(summary['paye'])}, "
        f"total deductions are "
        f"{money(summary['deductions'])}, "
        f"and net payroll is "
        f"{money(summary['net'])}."
    )

    return {
        "success": True,
        "intent": "summary",
        "answer": answer,
        "data": summary,
    }


# ============================================================
# ANSWER - PAYE
# ============================================================

def answer_paye(
    db: Session,
) -> dict[str, Any]:

    latest = get_latest_payroll(db)

    if latest is None:

        return {
            "success": False,
            "intent": "paye",
            "answer": (
                "There is no payroll data available."
            ),
        }

    previous = get_previous_payroll(
        db,
        latest,
    )

    current_paye = to_decimal(
        latest.total_paye
    )

    if previous is None:

        answer = (
            f"PAYE for {period_label(latest)} "
            f"is {money(current_paye)}."
        )

    else:

        previous_paye = to_decimal(
            previous.total_paye
        )

        change = (
            current_paye
            - previous_paye
        )

        change_percent = percentage_change(
            previous_paye,
            current_paye,
        )

        direction = (
            "increased"
            if change > 0
            else "decreased"
            if change < 0
            else "remained unchanged"
        )

        if change == 0:

            movement_text = (
                "It remained unchanged"
            )

        else:

            movement_text = (
                f"It {direction} by "
                f"{money(abs(change))} "
                f"({percentage(change_percent)})"
            )

        answer = (
            f"PAYE for {period_label(latest)} "
            f"is {money(current_paye)}. "
            f"{movement_text} compared with "
            f"{period_label(previous)}."
        )

    return {
        "success": True,
        "intent": "paye",
        "answer": answer,
    }


# ============================================================
# ANSWER - PENSION
# ============================================================

def answer_pension(
    db: Session,
) -> dict[str, Any]:

    latest = get_latest_payroll(db)

    if latest is None:

        return {
            "success": False,
            "intent": "pension",
            "answer": (
                "There is no payroll data available."
            ),
        }

    answer = (
        f"For {period_label(latest)}, "
        f"employee pension is "
        f"{money(latest.total_employee_pension)}, "
        f"while employer pension is "
        f"{money(latest.total_employer_pension)}."
    )

    return {
        "success": True,
        "intent": "pension",
        "answer": answer,
    }


# ============================================================
# ANSWER - NHF
# ============================================================

def answer_nhf(
    db: Session,
) -> dict[str, Any]:

    latest = get_latest_payroll(db)

    if latest is None:

        return {
            "success": False,
            "intent": "nhf",
            "answer": (
                "There is no payroll data available."
            ),
        }

    answer = (
        f"NHF for {period_label(latest)} "
        f"is {money(latest.total_nhf)}."
    )

    return {
        "success": True,
        "intent": "nhf",
        "answer": answer,
    }


# ============================================================
# ANSWER - NHIS
# ============================================================

def answer_nhis(
    db: Session,
) -> dict[str, Any]:

    latest = get_latest_payroll(db)

    if latest is None:

        return {
            "success": False,
            "intent": "nhis",
            "answer": (
                "There is no payroll data available."
            ),
        }

    answer = (
        f"NHIS for {period_label(latest)} "
        f"is {money(latest.total_nhis)}."
    )

    return {
        "success": True,
        "intent": "nhis",
        "answer": answer,
    }


# ============================================================
# ANSWER - HEADCOUNT
# ============================================================

def answer_headcount(
    db: Session,
) -> dict[str, Any]:

    latest = get_latest_payroll(db)

    if latest is None:

        return {
            "success": False,
            "intent": "headcount",
            "answer": (
                "There is no payroll data available."
            ),
        }

    previous = get_previous_payroll(
        db,
        latest,
    )

    current_count = (
        latest.employee_count or 0
    )

    if previous is None:

        answer = (
            f"The latest payroll has "
            f"{current_count} employees."
        )

    else:

        previous_count = (
            previous.employee_count or 0
        )

        change = (
            current_count
            - previous_count
        )

        if change > 0:

            movement = (
                f"increased by {change}"
            )

        elif change < 0:

            movement = (
                f"decreased by {abs(change)}"
            )

        else:

            movement = "remained unchanged"

        answer = (
            f"The latest payroll has "
            f"{current_count} employees. "
            f"Headcount {movement} compared with "
            f"{period_label(previous)}."
        )

    return {
        "success": True,
        "intent": "headcount",
        "answer": answer,
    }


# ============================================================
# ANSWER - SALARY MOVEMENTS
# ============================================================

def answer_salary_movements(
    db: Session,
) -> dict[str, Any]:

    movements = largest_salary_movements(
        db,
        limit=5,
    )

    if not movements:

        return {
            "success": True,
            "intent": "salary_movements",
            "answer": (
                "There is not enough historical payroll "
                "data to analyse salary movements."
            ),
            "data": [],
        }

    parts = [
        "The largest gross salary movements "
        "in the latest payroll are:"
    ]

    for index, item in enumerate(
        movements,
        start=1,
    ):

        if item["change"] > 0:

            direction = "increase"

        elif item["change"] < 0:

            direction = "decrease"

        else:

            direction = "no change"

        parts.append(
            (
                f"{index}. "
                f"{item['employee']} "
                f"({item['staff_no']}): "
                f"{direction} of "
                f"{money(abs(item['change']))} "
                f"({percentage(item['change_percent'])})."
            )
        )

    return {
        "success": True,
        "intent": "salary_movements",
        "answer": " ".join(parts),
        "data": movements,
    }


# ============================================================
# ANSWER - VARIANCE
# ============================================================

def answer_variance(
    db: Session,
) -> dict[str, Any]:

    latest = get_latest_payroll(db)

    if latest is None:

        return {
            "success": False,
            "intent": "variance",
            "answer": (
                "There is no payroll data available."
            ),
        }

    result = explain_payroll_variance(
        db=db,
        payroll_run_id=latest.id,
    )

    if not result.get("available"):

        return {
            "success": False,
            "intent": "variance",
            "answer": result.get(
                "message",
                "Variance analysis is not available."
            ),
        }

    return {
        "success": True,
        "intent": "variance",
        "answer": result.get(
            "explanation",
            "Payroll variance has been analysed."
        ),
        "data": result,
    }


# ============================================================
# ANSWER - FORECAST
# ============================================================

def answer_forecast(
    db: Session,
) -> dict[str, Any]:

    result = forecast_next_payroll(
        db=db,
        periods=6,
    )

    if not result.get("available"):

        return {
            "success": False,
            "intent": "forecast",
            "answer": result.get(
                "message",
                "Forecast is not available."
            ),
        }

    explanation = explain_payroll_forecast(
        result
    )

    forecast = result["forecast"]

    answer = (
        f"{explanation} "
        f"Expected gross payroll is "
        f"{money(forecast['gross'])}, "
        f"PAYE is "
        f"{money(forecast['paye'])}, "
        f"and net payroll is "
        f"{money(forecast['net'])}."
    )

    return {
        "success": True,
        "intent": "forecast",
        "answer": answer,
        "data": result,
    }


# ============================================================
# ANSWER - EMPLOYEE
# ============================================================

def answer_employee(
    db: Session,
    question: str,
) -> dict[str, Any]:

    employee = find_employee(
        db,
        question,
    )

    if employee is None:

        return {
            "success": False,
            "intent": "employee",
            "answer": (
                "I could not identify the employee "
                "from your question. Please provide "
                "the employee's name or staff number."
            ),
        }

    detail = employee_latest_payroll(
        db,
        employee.id,
    )

    if detail is None:

        return {
            "success": False,
            "intent": "employee",
            "answer": (
                f"No payroll record was found for "
                f"{employee.first_name} "
                f"{employee.last_name}."
            ),
        }

    q = question.lower()

    if "paye" in q:

        answer = (
            f"{detail['employee']} "
            f"({detail['staff_no']}) had PAYE of "
            f"{money(detail['paye'])} in "
            f"{detail['period']}."
        )

    elif (
        "net salary" in q
        or "net pay" in q
    ):

        answer = (
            f"{detail['employee']} "
            f"({detail['staff_no']}) had net salary of "
            f"{money(detail['net'])} in "
            f"{detail['period']}."
        )

    elif "gross" in q:

        answer = (
            f"{detail['employee']} "
            f"({detail['staff_no']}) had gross salary of "
            f"{money(detail['gross'])} in "
            f"{detail['period']}."
        )

    else:

        answer = (
            f"{detail['employee']} "
            f"({detail['staff_no']}) had gross salary of "
            f"{money(detail['gross'])}, "
            f"PAYE of "
            f"{money(detail['paye'])}, "
            f"total deductions of "
            f"{money(detail['deductions'])}, "
            f"and net salary of "
            f"{money(detail['net'])} "
            f"in {detail['period']}."
        )

    return {
        "success": True,
        "intent": "employee",
        "answer": answer,
        "data": detail,
    }


# ============================================================
# UNKNOWN QUESTION
# ============================================================

def answer_unknown() -> dict[str, Any]:

    return {
        "success": False,

        "intent": "unknown",

        "answer": (
            "I can answer questions about payroll totals, "
            "PAYE, pension, NHF, NHIS, employee counts, "
            "salary movements, payroll variance and "
            "employee cost forecasts. "
            "For example: "
            "\"Why did payroll increase this month?\" "
            "or "
            "\"Which employees had the largest salary increases?\""
        ),
    }


# ============================================================
# MAIN QUESTION ENGINE
# ============================================================

def answer_payroll_question(
    db: Session,
    question: str,
) -> dict[str, Any]:
    """
    Main entry point for natural-language payroll questions.
    """

    question = (
        question or ""
    ).strip()

    if not question:

        return answer_unknown()

    intent = classify_question(
        question
    )

    if intent == "summary":
        return answer_summary(db)

    if intent == "paye":
        return answer_paye(db)

    if intent == "pension":
        return answer_pension(db)

    if intent == "nhf":
        return answer_nhf(db)

    if intent == "nhis":
        return answer_nhis(db)

    if intent == "headcount":
        return answer_headcount(db)

    if intent == "salary_movements":
        return answer_salary_movements(db)

    if intent == "variance":
        return answer_variance(db)

    if intent == "forecast":
        return answer_forecast(db)

    if intent == "employee":
        return answer_employee(
            db,
            question,
        )

    return answer_unknown()
