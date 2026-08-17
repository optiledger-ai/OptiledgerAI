from decimal import Decimal, InvalidOperation

from sqlalchemy.orm import Session

from app.models.payroll import PayrollRun, PayrollItem
from app.models.employee import Employee


# ============================================================
# CONFIGURATION
# ============================================================

DEFAULT_THRESHOLD = Decimal("20.0")

HIGH_THRESHOLD = Decimal("50.0")
MEDIUM_THRESHOLD = Decimal("30.0")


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

    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return Decimal("0")


def percentage_change(
    previous: Decimal,
    current: Decimal,
) -> Decimal:
    """
    Calculate percentage movement from previous to current.

    If previous is zero:
        - current zero => 0%
        - current non-zero => 100%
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


def determine_severity(
    movement: Decimal,
) -> str:
    """
    Determine anomaly severity based on absolute percentage movement.
    """

    movement = abs(to_decimal(movement))

    if movement >= HIGH_THRESHOLD:
        return "high"

    if movement >= MEDIUM_THRESHOLD:
        return "medium"

    return "low"


def employee_name(employee: Employee) -> str:
    """
    Return a clean employee name.
    """

    first_name = (
        employee.first_name
        or ""
    ).strip()

    last_name = (
        employee.last_name
        or ""
    ).strip()

    return f"{first_name} {last_name}".strip()


def money(value: Decimal) -> str:
    """
    Format monetary values for explanations.
    """

    return f"{to_decimal(value):,.2f}"


def period_label(payroll: PayrollRun) -> str:
    """
    Return payroll period as MM/YYYY.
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
    payroll_run: PayrollRun,
):
    """
    Get the payroll run immediately preceding the selected
    payroll period.
    """

    return (
        db.query(PayrollRun)
        .filter(
            (
                (PayrollRun.period_year < payroll_run.period_year)
                |
                (
                    (PayrollRun.period_year == payroll_run.period_year)
                    &
                    (
                        PayrollRun.period_month
                        < payroll_run.period_month
                    )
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
# PAYROLL ITEMS
# ============================================================

def get_payroll_items_map(
    db: Session,
    payroll_run_id: int,
):
    """
    Return payroll items indexed by employee_id.
    """

    rows = (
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
# ADD ANOMALY
# ============================================================

def add_anomaly(
    anomalies: list,
    *,
    employee: Employee,
    anomaly_type: str,
    severity: str,
    description: str,
    explanation: str,
    previous_value=None,
    current_value=None,
    percentage=None,
    component: str | None = None,
):
    """
    Add a standardised anomaly record.
    """

    anomalies.append(
        {
            "employee_id": employee.id,

            "employee_name":
                employee_name(employee),

            "staff_no":
                employee.staff_no,

            "anomaly_type":
                anomaly_type,

            "severity":
                severity,

            "component":
                component,

            "description":
                description,

            "explanation":
                explanation,

            "previous_value":
                to_decimal(previous_value)
                if previous_value is not None
                else None,

            "current_value":
                to_decimal(current_value)
                if current_value is not None
                else None,

            "percentage_change":
                to_decimal(percentage)
                if percentage is not None
                else None,
        }
    )


# ============================================================
# SALARY MOVEMENT DETECTOR
# ============================================================

def detect_salary_movements(
    db: Session,
    current_payroll: PayrollRun,
    previous_payroll: PayrollRun,
    threshold: Decimal,
    anomalies: list,
):
    """
    Detect unusual employee salary and allowance movements.

    The comparison is performed employee-by-employee using the
    employee_id as the stable identifier.
    """

    current_items = get_payroll_items_map(
        db,
        current_payroll.id,
    )

    previous_items = get_payroll_items_map(
        db,
        previous_payroll.id,
    )

    # --------------------------------------------------------
    # CURRENT EMPLOYEES
    # --------------------------------------------------------

    for employee_id, current_data in current_items.items():

        current_item, current_employee = current_data

        previous_data = previous_items.get(
            employee_id
        )

        # ----------------------------------------------------
        # NEW EMPLOYEE
        # ----------------------------------------------------

        if previous_data is None:

            add_anomaly(
                anomalies,

                employee=current_employee,

                anomaly_type="new_employee",

                severity="low",

                description=(
                    "Employee appears in the current "
                    "payroll but not in the previous payroll."
                ),

                explanation=(
                    f"{employee_name(current_employee)} "
                    f"({current_employee.staff_no}) appears "
                    f"in payroll period "
                    f"{period_label(current_payroll)} "
                    f"but was not present in "
                    f"{period_label(previous_payroll)}. "
                    f"This should be reviewed to confirm "
                    f"that the employee is a valid new "
                    f"addition to the payroll."
                ),

                previous_value=Decimal("0"),

                current_value=(
                    current_item.gross_salary
                    or 0
                ),

                percentage=Decimal("100"),

                component="gross_salary",
            )

            continue

        previous_item, previous_employee = (
            previous_data
        )

        # ----------------------------------------------------
        # GROSS SALARY
        # ----------------------------------------------------

        previous_gross = to_decimal(
            previous_item.gross_salary
        )

        current_gross = to_decimal(
            current_item.gross_salary
        )

        gross_change = percentage_change(
            previous_gross,
            current_gross,
        )

        if abs(gross_change) >= threshold:

            direction = (
                "increased"
                if gross_change > 0
                else "decreased"
            )

            severity = determine_severity(
                gross_change
            )

            add_anomaly(
                anomalies,

                employee=current_employee,

                anomaly_type="salary_movement",

                severity=severity,

                description=(
                    f"Gross salary {direction} "
                    f"by {abs(gross_change):,.1f}%."
                ),

                explanation=(
                    f"{employee_name(current_employee)} "
                    f"({current_employee.staff_no}) "
                    f"had gross salary of "
                    f"{money(previous_gross)} in "
                    f"{period_label(previous_payroll)} "
                    f"and {money(current_gross)} in "
                    f"{period_label(current_payroll)}. "
                    f"This represents a "
                    f"{abs(gross_change):,.1f}% "
                    f"{direction}. The movement exceeds "
                    f"the configured anomaly threshold "
                    f"of {threshold:,.1f}% and should "
                    f"be reviewed."
                ),

                previous_value=previous_gross,

                current_value=current_gross,

                percentage=gross_change,

                component="gross_salary",
            )

        # ----------------------------------------------------
        # ALLOWANCES
        # ----------------------------------------------------

        allowance_fields = [
            (
                "basic_salary",
                "Basic Salary",
            ),
            (
                "housing_allowance",
                "Housing Allowance",
            ),
            (
                "transport_allowance",
                "Transport Allowance",
            ),
            (
                "meal_allowance",
                "Meal Allowance",
            ),
            (
                "utility_allowance",
                "Utility Allowance",
            ),
            (
                "responsibility_allowance",
                "Responsibility Allowance",
            ),
            (
                "other_allowances",
                "Other Allowances",
            ),
        ]

        for field_name, display_name in allowance_fields:

            previous_value = to_decimal(
                getattr(
                    previous_item,
                    field_name,
                    0,
                )
            )

            current_value = to_decimal(
                getattr(
                    current_item,
                    field_name,
                    0,
                )
            )

            movement = percentage_change(
                previous_value,
                current_value,
            )

            # ------------------------------------------------
            # Ignore insignificant changes
            # ------------------------------------------------

            if abs(movement) < threshold:
                continue

            # ------------------------------------------------
            # Both zero
            # ------------------------------------------------

            if (
                previous_value == 0
                and current_value == 0
            ):
                continue

            direction = (
                "increased"
                if movement > 0
                else "decreased"
            )

            severity = determine_severity(
                movement
            )

            add_anomaly(
                anomalies,

                employee=current_employee,

                anomaly_type="allowance_movement",

                severity=severity,

                description=(
                    f"{display_name} {direction} "
                    f"by {abs(movement):,.1f}%."
                ),

                explanation=(
                    f"{display_name} for "
                    f"{employee_name(current_employee)} "
                    f"({current_employee.staff_no}) "
                    f"{direction} from "
                    f"{money(previous_value)} to "
                    f"{money(current_value)}, "
                    f"a movement of "
                    f"{abs(movement):,.1f}%. "
                    f"The movement exceeds the "
                    f"configured threshold of "
                    f"{threshold:,.1f}% and should "
                    f"be reviewed."
                ),

                previous_value=previous_value,

                current_value=current_value,

                percentage=movement,

                component=field_name,
            )


# ============================================================
# PAYE ANOMALY DETECTOR
# ============================================================

def detect_paye_anomalies(
    db: Session,
    current_payroll: PayrollRun,
    previous_payroll: PayrollRun | None,
    threshold: Decimal,
    anomalies: list,
):
    """
    Detect significant PAYE movements relative to the
    employee's previous payroll.

    This is an initial rule-based detector. It does not
    attempt to determine whether the PAYE calculation itself
    is legally correct; it identifies movements that deserve
    review.
    """

    if previous_payroll is None:
        return

    current_items = get_payroll_items_map(
        db,
        current_payroll.id,
    )

    previous_items = get_payroll_items_map(
        db,
        previous_payroll.id,
    )

    for employee_id, current_data in current_items.items():

        current_item, employee = current_data

        previous_data = previous_items.get(
            employee_id
        )

        if previous_data is None:
            continue

        previous_item, _ = previous_data

        previous_paye = to_decimal(
            previous_item.paye
        )

        current_paye = to_decimal(
            current_item.paye
        )

        movement = percentage_change(
            previous_paye,
            current_paye,
        )

        if abs(movement) < threshold:
            continue

        direction = (
            "increased"
            if movement > 0
            else "decreased"
        )

        severity = determine_severity(
            movement
        )

        add_anomaly(
            anomalies,

            employee=employee,

            anomaly_type="paye_movement",

            severity=severity,

            description=(
                f"PAYE {direction} by "
                f"{abs(movement):,.1f}%."
            ),

            explanation=(
                f"PAYE for {employee_name(employee)} "
                f"({employee.staff_no}) changed from "
                f"{money(previous_paye)} to "
                f"{money(current_paye)}, representing "
                f"a {abs(movement):,.1f}% "
                f"{direction}. Review the employee's "
                f"taxable income, reliefs, deductions "
                f"and applicable PAYE calculation."
            ),

            previous_value=previous_paye,

            current_value=current_paye,

            percentage=movement,

            component="paye",
        )


# ============================================================
# DEDUCTION ANOMALY DETECTOR
# ============================================================

def detect_deduction_anomalies(
    db: Session,
    current_payroll: PayrollRun,
    previous_payroll: PayrollRun | None,
    threshold: Decimal,
    anomalies: list,
):
    """
    Detect significant total deduction movements.
    """

    if previous_payroll is None:
        return

    current_items = get_payroll_items_map(
        db,
        current_payroll.id,
    )

    previous_items = get_payroll_items_map(
        db,
        previous_payroll.id,
    )

    for employee_id, current_data in current_items.items():

        current_item, employee = current_data

        previous_data = previous_items.get(
            employee_id
        )

        if previous_data is None:
            continue

        previous_item, _ = previous_data

        previous_deductions = to_decimal(
            previous_item.total_deductions
        )

        current_deductions = to_decimal(
            current_item.total_deductions
        )

        movement = percentage_change(
            previous_deductions,
            current_deductions,
        )

        if abs(movement) < threshold:
            continue

        direction = (
            "increased"
            if movement > 0
            else "decreased"
        )

        severity = determine_severity(
            movement
        )

        add_anomaly(
            anomalies,

            employee=employee,

            anomaly_type="deduction_movement",

            severity=severity,

            description=(
                f"Total deductions {direction} "
                f"by {abs(movement):,.1f}%."
            ),

            explanation=(
                f"Total deductions for "
                f"{employee_name(employee)} "
                f"({employee.staff_no}) changed from "
                f"{money(previous_deductions)} to "
                f"{money(current_deductions)}, "
                f"a {abs(movement):,.1f}% "
                f"{direction}. Review pension, NHF, "
                f"NHIS, staff debit, loan repayment "
                f"and other deductions."
            ),

            previous_value=previous_deductions,

            current_value=current_deductions,

            percentage=movement,

            component="total_deductions",
        )


# ============================================================
# NET SALARY MOVEMENT DETECTOR
# ============================================================

def detect_net_salary_movements(
    db: Session,
    current_payroll: PayrollRun,
    previous_payroll: PayrollRun | None,
    threshold: Decimal,
    anomalies: list,
):
    """
    Detect significant changes in employee net salary.
    """

    if previous_payroll is None:
        return

    current_items = get_payroll_items_map(
        db,
        current_payroll.id,
    )

    previous_items = get_payroll_items_map(
        db,
        previous_payroll.id,
    )

    for employee_id, current_data in current_items.items():

        current_item, employee = current_data

        previous_data = previous_items.get(
            employee_id
        )

        if previous_data is None:
            continue

        previous_item, _ = previous_data

        previous_net = to_decimal(
            previous_item.net_salary
        )

        current_net = to_decimal(
            current_item.net_salary
        )

        movement = percentage_change(
            previous_net,
            current_net,
        )

        if abs(movement) < threshold:
            continue

        direction = (
            "increased"
            if movement > 0
            else "decreased"
        )

        severity = determine_severity(
            movement
        )

        add_anomaly(
            anomalies,

            employee=employee,

            anomaly_type="net_salary_movement",

            severity=severity,

            description=(
                f"Net salary {direction} by "
                f"{abs(movement):,.1f}%."
            ),

            explanation=(
                f"Net salary for "
                f"{employee_name(employee)} "
                f"({employee.staff_no}) changed from "
                f"{money(previous_net)} to "
                f"{money(current_net)}, "
                f"a {abs(movement):,.1f}% "
                f"{direction}. Review the corresponding "
                f"earnings and deductions."
            ),

            previous_value=previous_net,

            current_value=current_net,

            percentage=movement,

            component="net_salary",
        )


# ============================================================
# MAIN DETECTOR
# ============================================================

def detect_payroll_anomalies(
    db: Session,
    payroll_run_id: int,
    threshold: Decimal = DEFAULT_THRESHOLD,
):
    """
    Main payroll anomaly detection function.

    Returns a structured result consumed by the
    payroll anomaly route and template.
    """

    threshold = to_decimal(
        threshold
    )

    if threshold <= 0:
        threshold = DEFAULT_THRESHOLD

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

    # --------------------------------------------------------
    # EMPTY RESULT
    # --------------------------------------------------------

    result = {
        "payroll_run_id": payroll_run_id,

        "period_year": None,

        "period_month": None,

        "previous_payroll_run_id": None,

        "threshold": threshold,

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

    if current_payroll is None:
        return result

    result["period_year"] = (
        current_payroll.period_year
    )

    result["period_month"] = (
        current_payroll.period_month
    )

    # --------------------------------------------------------
    # PREVIOUS PAYROLL
    # --------------------------------------------------------

    previous_payroll = get_previous_payroll(
        db,
        current_payroll,
    )

    if previous_payroll is not None:

        result[
            "previous_payroll_run_id"
        ] = previous_payroll.id

    # --------------------------------------------------------
    # NO PREVIOUS PAYROLL
    # --------------------------------------------------------

    if previous_payroll is None:

        current_items = get_payroll_items_map(
            db,
            current_payroll.id,
        )

        for _, current_data in current_items.items():

            _, employee = current_data

            add_anomaly(
                result["anomalies"],

                employee=employee,

                anomaly_type="new_employee",

                severity="low",

                description=(
                    "Employee cannot be compared "
                    "with a previous payroll."
                ),

                explanation=(
                    f"{employee_name(employee)} "
                    f"({employee.staff_no}) appears "
                    f"in the first available payroll "
                    f"run. No previous payroll exists "
                    f"for comparison."
                ),

                previous_value=Decimal("0"),

                current_value=Decimal("0"),

                percentage=Decimal("0"),

                component=None,
            )

        result[
            "new_employee_count"
        ] = len(
            result["anomalies"]
        )

    else:

        # ----------------------------------------------------
        # SALARY MOVEMENTS
        # ----------------------------------------------------

        detect_salary_movements(
            db=db,

            current_payroll=current_payroll,

            previous_payroll=previous_payroll,

            threshold=threshold,

            anomalies=result[
                "anomalies"
            ],
        )

        # ----------------------------------------------------
        # PAYE
        # ----------------------------------------------------

        detect_paye_anomalies(
            db=db,

            current_payroll=current_payroll,

            previous_payroll=previous_payroll,

            threshold=threshold,

            anomalies=result[
                "anomalies"
            ],
        )

        # ----------------------------------------------------
        # DEDUCTIONS
        # ----------------------------------------------------

        detect_deduction_anomalies(
            db=db,

            current_payroll=current_payroll,

            previous_payroll=previous_payroll,

            threshold=threshold,

            anomalies=result[
                "anomalies"
            ],
        )

        # ----------------------------------------------------
        # NET SALARY
        # ----------------------------------------------------

        detect_net_salary_movements(
            db=db,

            current_payroll=current_payroll,

            previous_payroll=previous_payroll,

            threshold=threshold,

            anomalies=result[
                "anomalies"
            ],
        )

    # ========================================================
    # COUNTS
    # ========================================================

    anomalies = result[
        "anomalies"
    ]

    result[
        "total_anomalies"
    ] = len(anomalies)

    result[
        "high_count"
    ] = sum(
        1
        for anomaly in anomalies
        if anomaly.get("severity")
        == "high"
    )

    result[
        "medium_count"
    ] = sum(
        1
        for anomaly in anomalies
        if anomaly.get("severity")
        == "medium"
    )

    result[
        "low_count"
    ] = sum(
        1
        for anomaly in anomalies
        if anomaly.get("severity")
        == "low"
    )

    result[
        "salary_movement_count"
    ] = sum(
        1
        for anomaly in anomalies
        if anomaly.get("anomaly_type")
        in {
            "salary_movement",
            "allowance_movement",
        }
    )

    result[
        "paye_anomaly_count"
    ] = sum(
        1
        for anomaly in anomalies
        if anomaly.get("anomaly_type")
        == "paye_movement"
    )

    result[
        "deduction_anomaly_count"
    ] = sum(
        1
        for anomaly in anomalies
        if anomaly.get("anomaly_type")
        == "deduction_movement"
    )

    result[
        "net_salary_movement_count"
    ] = sum(
        1
        for anomaly in anomalies
        if anomaly.get("anomaly_type")
        == "net_salary_movement"
    )

    result[
        "new_employee_count"
    ] = sum(
        1
        for anomaly in anomalies
        if anomaly.get("anomaly_type")
        == "new_employee"
    )

    return result
