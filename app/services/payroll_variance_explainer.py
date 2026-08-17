from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session

from app.models.payroll import PayrollRun, PayrollItem
from app.models.employee import Employee


# ============================================================
# HELPERS
# ============================================================

def to_decimal(value) -> Decimal:
    """
    Safely convert database numeric values to Decimal.
    """

    if value is None:
        return Decimal("0")

    if isinstance(value, Decimal):
        return value

    return Decimal(str(value))


def money(value: Decimal) -> str:
    """
    Format a monetary value without a currency symbol.
    """

    return f"{to_decimal(value):,.2f}"


def percentage_change(
    previous: Decimal,
    current: Decimal,
) -> Decimal:
    """
    Calculate percentage change between two values.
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


def employee_name(
    employee: Employee,
) -> str:
    """
    Return employee's full name.
    """

    return (
        f"{employee.first_name or ''} "
        f"{employee.last_name or ''}"
    ).strip()


def period_label(
    payroll: PayrollRun,
) -> str:
    """
    Return MM/YYYY period label.
    """

    return (
        f"{payroll.period_month:02d}/"
        f"{payroll.period_year}"
    )


# ============================================================
# PREVIOUS PAYROLL
# ============================================================

def get_previous_payroll(
    db: Session,
    payroll: PayrollRun,
):
    """
    Retrieve the payroll run immediately preceding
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
# PAYROLL ITEM MAP
# ============================================================

def get_payroll_items(
    db: Session,
    payroll_run_id: int,
):
    """
    Retrieve payroll items with employee information.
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
            PayrollItem.payroll_run_id
            == payroll_run_id
        )
        .all()
    )

    return {
        item.employee_id: (
            item,
            employee,
        )
        for item, employee in rows
    }


# ============================================================
# COMPONENT CHANGE
# ============================================================

def component_change(
    previous_item: PayrollItem | None,
    current_item: PayrollItem | None,
    field_name: str,
) -> Decimal:

    previous_value = to_decimal(
        getattr(
            previous_item,
            field_name,
            0,
        )
        if previous_item is not None
        else 0
    )

    current_value = to_decimal(
        getattr(
            current_item,
            field_name,
            0,
        )
        if current_item is not None
        else 0
    )

    return current_value - previous_value


# ============================================================
# BUILD DRIVER
# ============================================================

def create_driver(
    name: str,
    amount: Decimal,
    description: str,
    category: str,
):
    """
    Create a payroll variance driver.
    """

    return {
        "name": name,
        "amount": float(amount),
        "description": description,
        "category": category,
    }


# ============================================================
# ANALYSE EMPLOYEE MOVEMENTS
# ============================================================

def analyse_employee_movements(
    db: Session,
    previous_payroll: PayrollRun,
    current_payroll: PayrollRun,
):
    """
    Analyse employee-level changes that explain
    the movement in payroll.
    """

    previous_items = get_payroll_items(
        db,
        previous_payroll.id,
    )

    current_items = get_payroll_items(
        db,
        current_payroll.id,
    )

    drivers = []

    new_employee_gross = Decimal("0")
    exited_employee_gross = Decimal("0")

    salary_movement = Decimal("0")
    allowance_movement = Decimal("0")

    new_employee_count = 0
    exited_employee_count = 0

    common_employees = (
        set(previous_items.keys())
        & set(current_items.keys())
    )

    # --------------------------------------------------------
    # NEW EMPLOYEES
    # --------------------------------------------------------

    new_employee_ids = (
        set(current_items.keys())
        - set(previous_items.keys())
    )

    for employee_id in new_employee_ids:

        current_item, employee = (
            current_items[employee_id]
        )

        gross = to_decimal(
            current_item.gross_salary
        )

        new_employee_gross += gross

        new_employee_count += 1

    # --------------------------------------------------------
    # EXITED EMPLOYEES
    # --------------------------------------------------------

    exited_employee_ids = (
        set(previous_items.keys())
        - set(current_items.keys())
    )

    for employee_id in exited_employee_ids:

        previous_item, employee = (
            previous_items[employee_id]
        )

        gross = to_decimal(
            previous_item.gross_salary
        )

        exited_employee_gross += gross

        exited_employee_count += 1

    # --------------------------------------------------------
    # COMMON EMPLOYEES
    # --------------------------------------------------------

    for employee_id in common_employees:

        previous_item, previous_employee = (
            previous_items[employee_id]
        )

        current_item, current_employee = (
            current_items[employee_id]
        )

        # ----------------------------------------------------
        # BASIC SALARY
        # ----------------------------------------------------

        salary_change = component_change(
            previous_item,
            current_item,
            "basic_salary",
        )

        salary_movement += salary_change

        # ----------------------------------------------------
        # ALLOWANCES
        # ----------------------------------------------------

        allowance_fields = [
            "housing_allowance",
            "transport_allowance",
            "meal_allowance",
            "utility_allowance",
            "responsibility_allowance",
            "other_allowances",
        ]

        employee_allowance_change = Decimal("0")

        for field_name in allowance_fields:

            employee_allowance_change += (
                component_change(
                    previous_item,
                    current_item,
                    field_name,
                )
            )

        allowance_movement += (
            employee_allowance_change
        )

    # --------------------------------------------------------
    # DRIVERS
    # --------------------------------------------------------

    if new_employee_gross != 0:

        drivers.append(
            create_driver(
                name="New employees",
                amount=new_employee_gross,
                description=(
                    f"{new_employee_count} new "
                    f"employee(s) added approximately "
                    f"{money(new_employee_gross)} "
                    "to gross payroll."
                ),
                category="headcount",
            )
        )

    if exited_employee_gross != 0:

        drivers.append(
            create_driver(
                name="Employees removed",
                amount=-exited_employee_gross,
                description=(
                    f"{exited_employee_count} employee(s) "
                    f"removed from payroll reduced gross "
                    f"payroll by approximately "
                    f"{money(exited_employee_gross)}."
                ),
                category="headcount",
            )
        )

    if salary_movement != 0:

        drivers.append(
            create_driver(
                name="Basic salary movements",
                amount=salary_movement,
                description=(
                    "Changes in basic salaries across "
                    "continuing employees contributed "
                    f"{money(salary_movement)} "
                    "to the payroll movement."
                ),
                category="salary",
            )
        )

    if allowance_movement != 0:

        drivers.append(
            create_driver(
                name="Allowance movements",
                amount=allowance_movement,
                description=(
                    "Changes in employee allowances "
                    "contributed approximately "
                    f"{money(allowance_movement)} "
                    "to the payroll movement."
                ),
                category="allowances",
            )
        )

    # --------------------------------------------------------
    # SORT DRIVERS
    # --------------------------------------------------------

    drivers.sort(
        key=lambda driver: abs(
            driver["amount"]
        ),
        reverse=True,
    )

    return {
        "drivers": drivers,

        "new_employee_count":
            new_employee_count,

        "exited_employee_count":
            exited_employee_count,

        "new_employee_gross":
            new_employee_gross,

        "exited_employee_gross":
            exited_employee_gross,

        "salary_movement":
            salary_movement,

        "allowance_movement":
            allowance_movement,
    }


# ============================================================
# STATUTORY VARIANCE
# ============================================================

def analyse_statutory_variance(
    previous_payroll: PayrollRun,
    current_payroll: PayrollRun,
):
    """
    Calculate period-to-period movements in statutory
    payroll obligations.
    """

    fields = [

        (
            "PAYE",
            "total_paye",
            "paye",
        ),

        (
            "Employee Pension",
            "total_employee_pension",
            "pension",
        ),

        (
            "Employer Pension",
            "total_employer_pension",
            "pension",
        ),

        (
            "NHF",
            "total_nhf",
            "nhf",
        ),

        (
            "NHIS",
            "total_nhis",
            "nhis",
        ),

        (
            "Total Deductions",
            "total_deductions",
            "deductions",
        ),

        (
            "Net Payroll",
            "total_net",
            "net_payroll",
        ),
    ]

    results = []

    for display_name, field_name, category in fields:

        previous_value = to_decimal(
            getattr(
                previous_payroll,
                field_name,
                0,
            )
        )

        current_value = to_decimal(
            getattr(
                current_payroll,
                field_name,
                0,
            )
        )

        change = (
            current_value
            - previous_value
        )

        percentage = percentage_change(
            previous_value,
            current_value,
        )

        results.append(
            {
                "name":
                    display_name,

                "category":
                    category,

                "previous":
                    float(previous_value),

                "current":
                    float(current_value),

                "change":
                    float(change),

                "percentage":
                    float(percentage),
            }
        )

    return results


# ============================================================
# MAIN VARIANCE ANALYSIS
# ============================================================

def explain_payroll_variance(
    db: Session,
    payroll_run_id: int,
) -> dict[str, Any]:
    """
    Produce a management-oriented explanation of the
    movement between the selected payroll and the previous
    payroll.
    """

    # --------------------------------------------------------
    # CURRENT PAYROLL
    # --------------------------------------------------------

    current_payroll = (
        db.query(PayrollRun)
        .filter(
            PayrollRun.id
            == payroll_run_id
        )
        .first()
    )

    if current_payroll is None:

        return {
            "available": False,

            "message":
                "Payroll run not found.",

            "drivers": [],
            "statutory": [],
        }

    # --------------------------------------------------------
    # PREVIOUS PAYROLL
    # --------------------------------------------------------

    previous_payroll = get_previous_payroll(
        db,
        current_payroll,
    )

    if previous_payroll is None:

        return {
            "available": False,

            "message": (
                "There is no previous payroll run "
                "available for variance analysis."
            ),

            "current_period": {
                "label":
                    period_label(
                        current_payroll
                    ),
            },

            "drivers": [],

            "statutory": [],
        }

    # --------------------------------------------------------
    # PAYROLL MOVEMENT
    # --------------------------------------------------------

    previous_gross = to_decimal(
        previous_payroll.total_gross
    )

    current_gross = to_decimal(
        current_payroll.total_gross
    )

    gross_change = (
        current_gross
        - previous_gross
    )

    gross_percentage = percentage_change(
        previous_gross,
        current_gross,
    )

    previous_net = to_decimal(
        previous_payroll.total_net
    )

    current_net = to_decimal(
        current_payroll.total_net
    )

    net_change = (
        current_net
        - previous_net
    )

    previous_count = (
        previous_payroll.employee_count
        or 0
    )

    current_count = (
        current_payroll.employee_count
        or 0
    )

    headcount_change = (
        current_count
        - previous_count
    )

    # --------------------------------------------------------
    # EMPLOYEE MOVEMENTS
    # --------------------------------------------------------

    employee_analysis = (
        analyse_employee_movements(
            db,
            previous_payroll,
            current_payroll,
        )
    )

    # --------------------------------------------------------
    # STATUTORY
    # --------------------------------------------------------

    statutory = analyse_statutory_variance(
        previous_payroll,
        current_payroll,
    )

    # --------------------------------------------------------
    # MANAGEMENT EXPLANATION
    # --------------------------------------------------------

    direction = (
        "increased"
        if gross_change > 0
        else "decreased"
        if gross_change < 0
        else "remained unchanged"
    )

    explanation_parts = []

    if gross_change != 0:

        explanation_parts.append(
            (
                f"Gross payroll {direction} by "
                f"{money(abs(gross_change))}, "
                f"representing a "
                f"{abs(gross_percentage):.2f}% "
                f"movement."
            )
        )

    if headcount_change > 0:

        explanation_parts.append(
            (
                f"Headcount increased by "
                f"{headcount_change} employee(s)."
            )
        )

    elif headcount_change < 0:

        explanation_parts.append(
            (
                f"Headcount decreased by "
                f"{abs(headcount_change)} employee(s)."
            )
        )

    # --------------------------------------------------------
    # MAIN DRIVERS
    # --------------------------------------------------------

    drivers = (
        employee_analysis["drivers"]
    )

    for driver in drivers[:4]:

        explanation_parts.append(
            driver["description"]
        )

    # --------------------------------------------------------
    # NET PAYROLL
    # --------------------------------------------------------

    if net_change > 0:

        explanation_parts.append(
            (
                f"Net payroll increased by "
                f"{money(net_change)}."
            )
        )

    elif net_change < 0:

        explanation_parts.append(
            (
                f"Net payroll decreased by "
                f"{money(abs(net_change))}."
            )
        )

    # --------------------------------------------------------
    # STATUTORY INSIGHT
    # --------------------------------------------------------

    statutory_insights = []

    for item in statutory:

        if abs(item["change"]) == 0:
            continue

        direction_word = (
            "increased"
            if item["change"] > 0
            else "decreased"
        )

        statutory_insights.append(
            (
                f"{item['name']} "
                f"{direction_word} by "
                f"{money(abs(item['change']))} "
                f"({abs(item['percentage']):.2f}%)."
            )
        )

    # --------------------------------------------------------
    # RESULT
    # --------------------------------------------------------

    return {
        "available": True,

        "current_period": {
            "label":
                period_label(
                    current_payroll
                ),

            "year":
                current_payroll.period_year,

            "month":
                current_payroll.period_month,

            "id":
                current_payroll.id,
        },

        "previous_period": {
            "label":
                period_label(
                    previous_payroll
                ),

            "year":
                previous_payroll.period_year,

            "month":
                previous_payroll.period_month,

            "id":
                previous_payroll.id,
        },

        "payroll": {
            "previous_gross":
                float(previous_gross),

            "current_gross":
                float(current_gross),

            "gross_change":
                float(gross_change),

            "gross_percentage":
                float(gross_percentage),

            "previous_net":
                float(previous_net),

            "current_net":
                float(current_net),

            "net_change":
                float(net_change),
        },

        "headcount": {
            "previous":
                previous_count,

            "current":
                current_count,

            "change":
                headcount_change,
        },

        "drivers":
            drivers,

        "employee_analysis":
            employee_analysis,

        "statutory":
            statutory,

        "statutory_insights":
            statutory_insights,

        "explanation":
            " ".join(
                explanation_parts
            ),
    }
