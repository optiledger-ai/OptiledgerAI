from decimal import Decimal
from typing import Any


# ============================================================
# HELPERS
# ============================================================

def to_decimal(value) -> Decimal:
    """
    Safely convert a value to Decimal.
    """

    if value is None:
        return Decimal("0")

    if isinstance(value, Decimal):
        return value

    return Decimal(str(value))


def money(value) -> str:
    """
    Format monetary values without a currency symbol.
    """

    return f"{to_decimal(value):,.2f}"


def pct(value) -> str:
    """
    Format percentage values.
    """

    return f"{to_decimal(value):,.2f}%"


def signed_pct(value) -> str:
    """
    Format percentage with an explicit sign.
    """

    value = to_decimal(value)

    if value > 0:
        return f"+{value:,.2f}%"

    return f"{value:,.2f}%"


# ============================================================
# BASE EXPLANATION
# ============================================================

def base_explanation(
    anomaly: dict[str, Any],
) -> str:
    """
    Create a concise explanation from the anomaly data.
    """

    employee = (
        anomaly.get("employee_name")
        or "Employee"
    )

    staff_no = (
        anomaly.get("staff_no")
        or "N/A"
    )

    anomaly_type = (
        anomaly.get("anomaly_type")
        or "anomaly"
    )

    previous = anomaly.get(
        "previous_value"
    )

    current = anomaly.get(
        "current_value"
    )

    change = anomaly.get(
        "percentage_change"
    )

    severity = (
        anomaly.get("severity")
        or "review"
    )

    employee_text = (
        f"{employee} ({staff_no})"
    )

    # --------------------------------------------------------
    # NEW EMPLOYEE
    # --------------------------------------------------------

    if anomaly_type == "new_employee":

        return (
            f"{employee_text} appears in the current "
            "payroll but was not present in the previous "
            "payroll. This may represent a new employee "
            "or a previously inactive employee returning "
            "to payroll."
        )

    # --------------------------------------------------------
    # SALARY
    # --------------------------------------------------------

    if anomaly_type == "salary_movement":

        return (
            f"{employee_text}'s gross salary moved from "
            f"{money(previous)} to {money(current)}, "
            f"a {signed_pct(change)} movement. "
            f"The movement was classified as "
            f"{severity} priority because it exceeded "
            "the configured salary-movement threshold."
        )

    # --------------------------------------------------------
    # ALLOWANCE
    # --------------------------------------------------------

    if anomaly_type == "allowance_movement":

        component = (
            anomaly.get("component")
            or "allowance"
        )

        return (
            f"{employee_text} recorded a significant "
            f"movement in {component.replace('_', ' ')} "
            f"from {money(previous)} to "
            f"{money(current)}, representing "
            f"{signed_pct(change)}. "
            "This component should be reviewed against "
            "the employee's compensation record."
        )

    # --------------------------------------------------------
    # PAYE
    # --------------------------------------------------------

    if anomaly_type == "paye_movement":

        return (
            f"{employee_text}'s PAYE changed from "
            f"{money(previous)} to {money(current)}, "
            f"a {signed_pct(change)} movement. "
            "Review the employee's taxable income, "
            "allowances, pension deductions and the "
            "underlying PAYE calculation."
        )

    # --------------------------------------------------------
    # DEDUCTIONS
    # --------------------------------------------------------

    if anomaly_type == "deduction_movement":

        return (
            f"{employee_text}'s total deductions changed "
            f"from {money(previous)} to "
            f"{money(current)}, a {signed_pct(change)} "
            "movement. Review pension, NHF, NHIS, loans, "
            "staff debits and other deductions."
        )

    # --------------------------------------------------------
    # NET SALARY
    # --------------------------------------------------------

    if anomaly_type == "net_salary_movement":

        return (
            f"{employee_text}'s net salary changed from "
            f"{money(previous)} to {money(current)}, "
            f"a {signed_pct(change)} movement. "
            "Review the corresponding earnings and "
            "deduction changes to understand the movement."
        )

    # --------------------------------------------------------
    # DEFAULT
    # --------------------------------------------------------

    return (
        f"{employee_text} was flagged because a payroll "
        "value changed significantly compared with the "
        "previous payroll period."
    )


# ============================================================
# PAYE VS SALARY EXPLANATION
# ============================================================

def explain_paye_vs_salary(
    *,
    employee_name: str,
    previous_gross,
    current_gross,
    previous_paye,
    current_paye,
) -> dict[str, Any]:
    """
    Compare PAYE movement with gross-salary movement.
    """

    previous_gross = to_decimal(
        previous_gross
    )

    current_gross = to_decimal(
        current_gross
    )

    previous_paye = to_decimal(
        previous_paye
    )

    current_paye = to_decimal(
        current_paye
    )

    # --------------------------------------------------------
    # MOVEMENTS
    # --------------------------------------------------------

    if previous_gross == 0:

        gross_change = (
            Decimal("100")
            if current_gross != 0
            else Decimal("0")
        )

    else:

        gross_change = (
            (current_gross - previous_gross)
            / abs(previous_gross)
            * Decimal("100")
        )

    if previous_paye == 0:

        paye_change = (
            Decimal("100")
            if current_paye != 0
            else Decimal("0")
        )

    else:

        paye_change = (
            (current_paye - previous_paye)
            / abs(previous_paye)
            * Decimal("100")
        )

    # --------------------------------------------------------
    # DIFFERENCE
    # --------------------------------------------------------

    relative_gap = (
        paye_change
        - gross_change
    )

    # --------------------------------------------------------
    # INTERPRETATION
    # --------------------------------------------------------

    if (
        abs(relative_gap)
        < Decimal("10")
    ):

        interpretation = (
            "PAYE movement is broadly consistent "
            "with the gross-salary movement."
        )

    elif relative_gap > 0:

        interpretation = (
            "PAYE increased materially faster than "
            "gross salary. Review taxable income, "
            "allowances, pension deductions, reliefs "
            "and the PAYE calculation."
        )

    else:

        interpretation = (
            "PAYE moved less than gross salary. "
            "Review the employee's taxable income "
            "and applicable deductions or reliefs."
        )

    # --------------------------------------------------------
    # RESULT
    # --------------------------------------------------------

    return {
        "employee":
            employee_name,

        "previous_gross":
            previous_gross,

        "current_gross":
            current_gross,

        "gross_change":
            gross_change,

        "previous_paye":
            previous_paye,

        "current_paye":
            current_paye,

        "paye_change":
            paye_change,

        "relative_gap":
            relative_gap,

        "interpretation":
            interpretation,
    }


# ============================================================
# ANOMALY EXPLANATION
# ============================================================

def explain_anomaly(
    anomaly: dict[str, Any],
) -> dict[str, Any]:
    """
    Create an explainable-AI record for an anomaly.
    """

    explanation = base_explanation(
        anomaly
    )

    return {
        "employee_id":
            anomaly.get("employee_id"),

        "employee_name":
            anomaly.get("employee_name"),

        "staff_no":
            anomaly.get("staff_no"),

        "anomaly_type":
            anomaly.get("anomaly_type"),

        "severity":
            anomaly.get("severity"),

        "component":
            anomaly.get("component"),

        "previous_value":
            anomaly.get("previous_value"),

        "current_value":
            anomaly.get("current_value"),

        "percentage_change":
            anomaly.get("percentage_change"),

        "explanation":
            explanation,

        "review_action":
            recommended_action(
                anomaly
            ),
    }


# ============================================================
# RECOMMENDED REVIEW ACTION
# ============================================================

def recommended_action(
    anomaly: dict[str, Any],
) -> str:
    """
    Provide a suggested human review action.
    """

    anomaly_type = (
        anomaly.get("anomaly_type")
        or ""
    )

    severity = (
        anomaly.get("severity")
        or "low"
    )

    if anomaly_type == "salary_movement":

        if severity == "high":

            return (
                "Review the employee's compensation "
                "record, approval history and effective "
                "date before payroll approval."
            )

        return (
            "Review the employee's salary change "
            "against the approved compensation record."
        )

    if anomaly_type == "allowance_movement":

        return (
            "Verify the allowance change, effective date "
            "and supporting approval."
        )

    if anomaly_type == "paye_movement":

        return (
            "Review taxable income, statutory deductions "
            "and the PAYE calculation before filing."
        )

    if anomaly_type == "deduction_movement":

        return (
            "Review pension, NHF, NHIS, loan, staff debit "
            "and other deduction inputs."
        )

    if anomaly_type == "net_salary_movement":

        return (
            "Review the employee's earnings and deductions "
            "to identify the source of the net-pay movement."
        )

    if anomaly_type == "new_employee":

        return (
            "Confirm the employee's employment status, "
            "start date and payroll inclusion."
        )

    if severity == "high":

        return (
            "Perform a detailed payroll review before approval."
        )

    return (
        "Review the flagged payroll record."
    )


# ============================================================
# EXPLAIN ANOMALY COLLECTION
# ============================================================

def explain_anomalies(
    anomalies: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Explain a collection of detected anomalies.
    """

    return [
        explain_anomaly(
            anomaly
        )
        for anomaly in anomalies
    ]
