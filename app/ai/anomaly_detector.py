from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session

from app.models.payroll import PayrollRun, PayrollItem
from app.models.employee import Employee


# ============================================================
# CONFIGURATION
# ============================================================

SALARY_CHANGE_THRESHOLD = Decimal("20.00")
PAYE_CHANGE_THRESHOLD = Decimal("30.00")
NET_SALARY_CHANGE_THRESHOLD = Decimal("20.00")
DEDUCTION_CHANGE_THRESHOLD = Decimal("30.00")

HEADCOUNT_CHANGE_THRESHOLD = Decimal("10.00")


# ============================================================
# HELPERS
# ============================================================

def to_decimal(value: Any) -> Decimal:
    """
    Safely convert database numeric values to Decimal.
    """

    if value is None:
        return Decimal("0")

    if isinstance(value, Decimal):
        return value

    return Decimal(str(value))


def percentage_change(
    previous: Decimal,
    current: Decimal,
) -> Decimal | None:
    """
    Calculate percentage change.

    Returns None where the previous value is zero.
    """

    previous = to_decimal(previous)
    current = to_decimal(current)

    if previous == 0:
        return None

    return (
        (current - previous)
        / abs(previous)
        * Decimal("100")
    )


def format_money(value: Decimal) -> str:
    """
    Format a monetary value for display.
    """

    return f"₦{float(value):,.2f}"


def get_employee_name(employee: Employee) -> str:
    """
    Return a consistent employee name.
    """

    return (
        f"{employee.first_name or ''} "
        f"{employee.last_name or ''}"
    ).strip()


# ============================================================
# GET PAYROLL PERIODS
# ============================================================

def get_previous_payroll(
    db: Session,
    payroll_run: PayrollRun,
) -> PayrollRun | None:
    """
    Retrieve the immediately preceding payroll run.
    """

    return (
        db.query(PayrollRun)
        .filter(
            PayrollRun.period_year * 100
            + PayrollRun.period_month
            <
            payroll_run.period_year * 100
            + payroll_run.period_month
        )
        .order_by(
            PayrollRun.period_year.desc(),
            PayrollRun.period_month.desc(),
        )
        .first()
    )


# ============================================================
# EMPLOYEE PAYROLL DATA
# ============================================================

def get_employee_payroll_map(
    db: Session,
    payroll_run_id: int,
) -> dict[int, dict[str, Any]]:
    """
    Return payroll information indexed by employee ID.
    """

    rows = (
        db.query(
            PayrollItem,
            Employee,
        )
        .join(
            Employee,
            Employee.id == PayrollItem.employee_id,
        )
        .filter(
            PayrollItem.payroll_run_id == payroll_run_id,
        )
        .all()
    )

    result = {}

    for item, employee in rows:

        result[employee.id] = {
            "employee_id": employee.id,
            "staff_no": employee.staff_no,
            "employee": get_employee_name(employee),

            "gross_salary": to_decimal(
                item.gross_salary
            ),

            "taxable_income": to_decimal(
                item.taxable_income
            ),

            "paye": to_decimal(
                item.paye
            ),

            "employee_pension": to_decimal(
                item.employee_pension
            ),

            "employer_pension": to_decimal(
                item.employer_pension
            ),

            "nhf": to_decimal(
                item.nhf
            ),

            "nhis": to_decimal(
                item.nhis
            ),

            "total_deductions": to_decimal(
                item.total_deductions
            ),

            "net_salary": to_decimal(
                item.net_salary
            ),
        }

    return result


# ============================================================
# CREATE ANOMALY
# ============================================================

def create_anomaly(
    *,
    category: str,
    severity: str,
    employee_id: int | None,
    staff_no: str | None,
    employee: str | None,
    title: str,
    description: str,
    previous_value: Decimal | None = None,
    current_value: Decimal | None = None,
    percentage: Decimal | None = None,
) -> dict[str, Any]:

    return {
        "category": category,
        "severity": severity,

        "employee_id": employee_id,
        "staff_no": staff_no,
        "employee": employee,

        "title": title,
        "description": description,

        "previous_value": (
            float(previous_value)
            if previous_value is not None
            else None
        ),

        "current_value": (
            float(current_value)
            if current_value is not None
            else None
        ),

        "percentage_change": (
            float(percentage)
            if percentage is not None
            else None
        ),
    }


# ============================================================
# EMPLOYEE MOVEMENT ANALYSIS
# ============================================================

def detect_employee_movements(
    db: Session,
    current_payroll: PayrollRun,
    previous_payroll: PayrollRun,
) -> list[dict[str, Any]]:
    """
    Detect unusual employee-level payroll movements.
    """

    anomalies = []

    current = get_employee_payroll_map(
        db,
        current_payroll.id,
    )

    previous = get_employee_payroll_map(
        db,
        previous_payroll.id,
    )

    # --------------------------------------------------------
    # EMPLOYEES PRESENT IN BOTH PAYROLLS
    # --------------------------------------------------------

    common_employee_ids = (
        set(current.keys())
        & set(previous.keys())
    )

    for employee_id in common_employee_ids:

        current_employee = current[employee_id]
        previous_employee = previous[employee_id]

        # ====================================================
        # GROSS SALARY
        # ====================================================

        previous_gross = previous_employee[
            "gross_salary"
        ]

        current_gross = current_employee[
            "gross_salary"
        ]

        gross_change = percentage_change(
            previous_gross,
            current_gross,
        )

        if (
            gross_change is not None
            and abs(gross_change)
            >= SALARY_CHANGE_THRESHOLD
        ):

            direction = (
                "increased"
                if gross_change > 0
                else "decreased"
            )

            severity = (
                "high"
                if abs(gross_change) >= Decimal("50")
                else "medium"
            )

            anomalies.append(
                create_anomaly(
                    category="salary",
                    severity=severity,

                    employee_id=employee_id,
                    staff_no=current_employee["staff_no"],
                    employee=current_employee["employee"],

                    title="Unusual salary movement",

                    description=(
                        f"Gross salary {direction} by "
                        f"{abs(float(gross_change)):.2f}% "
                        f"from "
                        f"{format_money(previous_gross)} "
                        f"to "
                        f"{format_money(current_gross)}."
                    ),

                    previous_value=previous_gross,
                    current_value=current_gross,
                    percentage=gross_change,
                )
            )

        # ====================================================
        # PAYE
        # ====================================================

        previous_paye = previous_employee[
            "paye"
        ]

        current_paye = current_employee[
            "paye"
        ]

        paye_change = percentage_change(
            previous_paye,
            current_paye,
        )

        if (
            paye_change is not None
            and abs(paye_change)
            >= PAYE_CHANGE_THRESHOLD
        ):

            direction = (
                "increased"
                if paye_change > 0
                else "decreased"
            )

            severity = (
                "high"
                if abs(paye_change) >= Decimal("75")
                else "medium"
            )

            anomalies.append(
                create_anomaly(
                    category="paye",
                    severity=severity,

                    employee_id=employee_id,
                    staff_no=current_employee["staff_no"],
                    employee=current_employee["employee"],

                    title="PAYE movement detected",

                    description=(
                        f"PAYE {direction} by "
                        f"{abs(float(paye_change)):.2f}% "
                        f"from "
                        f"{format_money(previous_paye)} "
                        f"to "
                        f"{format_money(current_paye)}."
                    ),

                    previous_value=previous_paye,
                    current_value=current_paye,
                    percentage=paye_change,
                )
            )

        # ====================================================
        # NET SALARY
        # ====================================================

        previous_net = previous_employee[
            "net_salary"
        ]

        current_net = current_employee[
            "net_salary"
        ]

        net_change = percentage_change(
            previous_net,
            current_net,
        )

        if (
            net_change is not None
            and abs(net_change)
            >= NET_SALARY_CHANGE_THRESHOLD
        ):

            direction = (
                "increased"
                if net_change > 0
                else "decreased"
            )

            anomalies.append(
                create_anomaly(
                    category="net_salary",
                    severity="medium",

                    employee_id=employee_id,
                    staff_no=current_employee["staff_no"],
                    employee=current_employee["employee"],

                    title="Unusual net salary movement",

                    description=(
                        f"Net salary {direction} by "
                        f"{abs(float(net_change)):.2f}% "
                        f"from "
                        f"{format_money(previous_net)} "
                        f"to "
                        f"{format_money(current_net)}."
                    ),

                    previous_value=previous_net,
                    current_value=current_net,
                    percentage=net_change,
                )
            )

        # ====================================================
        # TOTAL DEDUCTIONS
        # ====================================================

        previous_deductions = previous_employee[
            "total_deductions"
        ]

        current_deductions = current_employee[
            "total_deductions"
        ]

        deduction_change = percentage_change(
            previous_deductions,
            current_deductions,
        )

        if (
            deduction_change is not None
            and abs(deduction_change)
            >= DEDUCTION_CHANGE_THRESHOLD
        ):

            anomalies.append(
                create_anomaly(
                    category="deductions",
                    severity="medium",

                    employee_id=employee_id,
                    staff_no=current_employee["staff_no"],
                    employee=current_employee["employee"],

                    title="Unusual deduction movement",

                    description=(
                        "Total employee deductions changed "
                        f"by {abs(float(deduction_change)):.2f}% "
                        "compared with the previous payroll."
                    ),

                    previous_value=previous_deductions,
                    current_value=current_deductions,
                    percentage=deduction_change,
                )
            )

    # ========================================================
    # NEW EMPLOYEES
    # ========================================================

    new_employee_ids = (
        set(current.keys())
        - set(previous.keys())
    )

    for employee_id in new_employee_ids:

        employee = current[employee_id]

        anomalies.append(
            create_anomaly(
                category="headcount",
                severity="low",

                employee_id=employee_id,
                staff_no=employee["staff_no"],
                employee=employee["employee"],

                title="New employee on payroll",

                description=(
                    "Employee appears in the current payroll "
                    "but was not present in the previous payroll."
                ),

                current_value=employee["gross_salary"],
            )
        )

    # ========================================================
    # EMPLOYEES NO LONGER PRESENT
    # ========================================================

    removed_employee_ids = (
        set(previous.keys())
        - set(current.keys())
    )

    for employee_id in removed_employee_ids:

        employee = previous[employee_id]

        anomalies.append(
            create_anomaly(
                category="headcount",
                severity="low",

                employee_id=employee_id,
                staff_no=employee["staff_no"],
                employee=employee["employee"],

                title="Employee no longer on payroll",

                description=(
                    "Employee was present in the previous "
                    "payroll but is absent from the current payroll."
                ),

                previous_value=employee["gross_salary"],
            )
        )

    return anomalies


# ============================================================
# HEADCOUNT ANALYSIS
# ============================================================

def detect_headcount_anomaly(
    current_payroll: PayrollRun,
    previous_payroll: PayrollRun,
) -> list[dict[str, Any]]:

    anomalies = []

    previous_count = Decimal(
        str(previous_payroll.employee_count or 0)
    )

    current_count = Decimal(
        str(current_payroll.employee_count or 0)
    )

    change = percentage_change(
        previous_count,
        current_count,
    )

    if (
        change is not None
        and abs(change)
        >= HEADCOUNT_CHANGE_THRESHOLD
    ):

        direction = (
            "increased"
            if change > 0
            else "decreased"
        )

        anomalies.append(
            create_anomaly(
                category="headcount",
                severity="medium",

                employee_id=None,
                staff_no=None,
                employee=None,

                title="Payroll headcount movement",

                description=(
                    f"Payroll headcount {direction} by "
                    f"{abs(float(change)):.2f}% "
                    f"from {int(previous_count)} "
                    f"to {int(current_count)} employees."
                ),

                previous_value=previous_count,
                current_value=current_count,
                percentage=change,
            )
        )

    return anomalies


# ============================================================
# MAIN ANOMALY DETECTION FUNCTION
# ============================================================

def detect_payroll_anomalies(
    db: Session,
    payroll_run_id: int,
) -> dict[str, Any]:
    """
    Analyse a payroll run against the immediately
    preceding payroll run.
    """

    current_payroll = (
        db.query(PayrollRun)
        .filter(
            PayrollRun.id == payroll_run_id
        )
        .first()
    )

    if current_payroll is None:

        return {
            "success": False,
            "message": "Payroll run not found.",
            "payroll_run_id": payroll_run_id,
            "anomalies": [],
            "summary": {
                "total": 0,
                "high": 0,
                "medium": 0,
                "low": 0,
            },
        }

    previous_payroll = get_previous_payroll(
        db,
        current_payroll,
    )

    if previous_payroll is None:

        return {
            "success": True,
            "message": (
                "No previous payroll run is available "
                "for comparison."
            ),
            "payroll_run_id": current_payroll.id,
            "current_period": (
                current_payroll.period_month,
                current_payroll.period_year,
            ),
            "previous_period": None,
            "anomalies": [],
            "summary": {
                "total": 0,
                "high": 0,
                "medium": 0,
                "low": 0,
            },
        }

    anomalies = []

    # --------------------------------------------------------
    # EMPLOYEE-LEVEL ANALYSIS
    # --------------------------------------------------------

    anomalies.extend(
        detect_employee_movements(
            db,
            current_payroll,
            previous_payroll,
        )
    )

    # --------------------------------------------------------
    # HEADCOUNT ANALYSIS
    # --------------------------------------------------------

    anomalies.extend(
        detect_headcount_anomaly(
            current_payroll,
            previous_payroll,
        )
    )

    # --------------------------------------------------------
    # SUMMARY
    # --------------------------------------------------------

    high_count = sum(
        1
        for anomaly in anomalies
        if anomaly["severity"] == "high"
    )

    medium_count = sum(
        1
        for anomaly in anomalies
        if anomaly["severity"] == "medium"
    )

    low_count = sum(
        1
        for anomaly in anomalies
        if anomaly["severity"] == "low"
    )

    # Highest severity first
    severity_order = {
        "high": 1,
        "medium": 2,
        "low": 3,
    }

    anomalies.sort(
        key=lambda item: severity_order.get(
            item["severity"],
            99,
        )
    )

    return {
        "success": True,

        "message": (
            "Payroll anomaly analysis completed."
        ),

        "payroll_run_id": current_payroll.id,

        "current_period": {
            "month": current_payroll.period_month,
            "year": current_payroll.period_year,
        },

        "previous_period": {
            "month": previous_payroll.period_month,
            "year": previous_payroll.period_year,
        },

        "summary": {
            "total": len(anomalies),
            "high": high_count,
            "medium": medium_count,
            "low": low_count,
        },

        "anomalies": anomalies,
    }
