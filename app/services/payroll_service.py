from decimal import Decimal, ROUND_HALF_UP

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.employee import Employee
from app.models.payroll import (
    PayrollRun,
    PayrollItem,
    EmployeeCompensation,
)

from app.services.compensation_service import (
    get_active_compensation,
)

from app.services.statutory_service import (
    calculate_pension,
    calculate_nhf,
    calculate_nhis,
)

from app.services.tax_engine import (
    calculate_monthly_paye,
)


# =====================================================
# MONEY UTILITY
# =====================================================

def money(value) -> Decimal:
    """
    Convert a value to Decimal and round to 2 decimal places.
    """

    return Decimal(
        str(value or 0)
    ).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


# =====================================================
# MONTHLY SALARY
# =====================================================

def calculate_monthly_salary(
    annual_salary
) -> Decimal:
    """
    Convert annual salary to monthly salary.
    """

    annual_salary = money(
        annual_salary
    )

    return (
        annual_salary / Decimal("12")
    ).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


# =====================================================
# PAYROLL RUN
# =====================================================

def create_payroll_run(
    db: Session,
    year: int,
    month: int,
    employee_ids: list[int] | None = None,
):
    """
    Create a payroll run for the specified year and month.

    If employee_ids is supplied, only those active employees
    will be processed.

    If employee_ids is not supplied, all active employees
    will be processed.

    Every employee must have an active compensation record
    before payroll can be created.
    """

    # -------------------------------------------------
    # Validate month
    # -------------------------------------------------

    if month < 1 or month > 12:

        raise HTTPException(
            status_code=400,
            detail="Payroll month must be between 1 and 12."
        )

    # -------------------------------------------------
    # Check whether payroll already exists
    # -------------------------------------------------

    existing_run = (
        db.query(PayrollRun)
        .filter(
            PayrollRun.period_year == year,
            PayrollRun.period_month == month
        )
        .first()
    )

    if existing_run:

        raise HTTPException(
            status_code=400,
            detail=(
                f"Payroll for {month}/{year} "
                "already exists."
            )
        )

    # -------------------------------------------------
    # Get active employees
    # -------------------------------------------------

    employees_query = (
        db.query(Employee)
        .filter(
            Employee.is_active == True
        )
    )

    # -------------------------------------------------
    # Optional employee filter
    # -------------------------------------------------

    if employee_ids:

        employees_query = (
            employees_query.filter(
                Employee.id.in_(employee_ids)
            )
        )

    employees = (
        employees_query
        .order_by(
            Employee.last_name,
            Employee.first_name
        )
        .all()
    )

    if not employees:

        raise HTTPException(
            status_code=400,
            detail="There are no active employees to process."
        )

    # -------------------------------------------------
    # Validate employee compensation BEFORE creating
    # payroll run
    # -------------------------------------------------

    employees_without_compensation = []

    compensation_records = {}

    for employee in employees:

        compensation = get_active_compensation(
            db,
            employee.id
        )

        if compensation is None:

            employees_without_compensation.append(
                f"{employee.staff_no} - "
                f"{employee.first_name} "
                f"{employee.last_name}"
            )

        else:

            compensation_records[
                employee.id
            ] = compensation

    # -------------------------------------------------
    # Stop payroll if any employee lacks compensation
    # -------------------------------------------------

    if employees_without_compensation:

        raise HTTPException(
            status_code=400,
            detail=(
                "Payroll cannot be created because "
                "the following active employees have "
                "no active compensation record: "
                + ", ".join(
                    employees_without_compensation
                )
            )
        )

    # -------------------------------------------------
    # Create payroll run
    # -------------------------------------------------

    payroll_run = PayrollRun(

        period_year=year,

        period_month=month,

        status="draft",

        employee_count=0,

        total_gross=0,

        total_paye=0,

        total_employee_pension=0,

        total_employer_pension=0,

        total_nhf=0,

        total_nhis=0,

        total_staff_debit=0,

        total_loan_repayment=0,

        total_other_deductions=0,

        total_deductions=0,

        total_net=0,
    )

    db.add(
        payroll_run
    )

    db.flush()

    # -------------------------------------------------
    # Payroll totals
    # -------------------------------------------------

    employee_count = 0

    total_gross = Decimal("0.00")

    total_paye = Decimal("0.00")

    total_employee_pension = Decimal("0.00")

    total_employer_pension = Decimal("0.00")

    total_nhf = Decimal("0.00")

    total_nhis = Decimal("0.00")

    total_staff_debit = Decimal("0.00")

    total_loan_repayment = Decimal("0.00")

    total_other_deductions = Decimal("0.00")

    total_deductions = Decimal("0.00")

    total_net = Decimal("0.00")

    # -------------------------------------------------
    # Process employees
    # -------------------------------------------------

    for employee in employees:

        # -------------------------------------------------
        # Get validated compensation
        # -------------------------------------------------

        compensation = compensation_records[
            employee.id
        ]

        # -------------------------------------------------
        # Salary components
        # -------------------------------------------------

        basic_salary = money(
            compensation.basic_salary
        )

        housing_allowance = money(
            compensation.housing_allowance
        )

        transport_allowance = money(
            compensation.transport_allowance
        )

        meal_allowance = money(
            compensation.meal_allowance
        )

        utility_allowance = money(
            compensation.utility_allowance
        )

        responsibility_allowance = money(
            compensation.responsibility_allowance
        )

        other_allowances = money(
            compensation.other_allowances
        )

        # -------------------------------------------------
        # Gross salary
        # -------------------------------------------------

        gross_salary = (
            basic_salary
            + housing_allowance
            + transport_allowance
            + meal_allowance
            + utility_allowance
            + responsibility_allowance
            + other_allowances
        )

        gross_salary = money(
            gross_salary
        )

        # -------------------------------------------------
        # Pension
        #
        # Pensionable emoluments:
        # Basic + Housing + Transport
        # -------------------------------------------------

        pension_result = calculate_pension(
            basic_salary,
            housing_allowance,
            transport_allowance
        )

        pensionable_emoluments = money(
            pension_result[
                "pensionable_emoluments"
            ]
        )

        employee_pension = money(
            pension_result[
                "employee_pension"
            ]
        )

        employer_pension = money(
            pension_result[
                "employer_pension"
            ]
        )

        # -------------------------------------------------
        # NHF
        #
        # Calculated by statutory_service
        # -------------------------------------------------

        nhf = money(
            calculate_nhf(
                basic_salary
            )
        )

        # -------------------------------------------------
        # NHIS
        #
        # Calculated by statutory_service
        # -------------------------------------------------

        nhis = money(
            calculate_nhis(
                basic_salary
            )
        )

        # -------------------------------------------------
        # Employee-specific deductions
        #
        # These will later come from dedicated
        # employee deduction structures.
        #
        # For now they default to zero.
        # -------------------------------------------------

        staff_debit = Decimal(
            "0.00"
        )

        loan_repayment = Decimal(
            "0.00"
        )

        other_deductions = Decimal(
            "0.00"
        )

        # =================================================
        # PAYE TAX ENGINE
        # =================================================
        #
        # Payroll is monthly, while the tax engine performs
        # the Nigerian individual tax calculation on an
        # annualised basis.
        #
        # Therefore monthly figures are multiplied by 12
        # before being sent to the tax engine.
        # =================================================

        annual_gross_salary = (
            gross_salary
            * Decimal("12")
        )

        annual_employee_pension = (
            employee_pension
            * Decimal("12")
        )

        annual_nhf = (
            nhf
            * Decimal("12")
        )

        annual_nhis = (
            nhis
            * Decimal("12")
        )

        # -------------------------------------------------
        # Calculate PAYE
        # -------------------------------------------------

        tax_result = calculate_monthly_paye(

            annual_gross_income=(
                annual_gross_salary
            ),

            employee_pension=(
                annual_employee_pension
            ),

            nhf=(
                annual_nhf
            ),

            nhis=(
                annual_nhis
            ),
        )

        # -------------------------------------------------
        # Monthly PAYE
        # -------------------------------------------------

        paye = money(
            tax_result[
                "monthly_paye"
            ]
        )

        # -------------------------------------------------
        # Monthly taxable / chargeable income
        #
        # The tax engine returns annual chargeable income.
        # Store the monthly equivalent in PayrollItem.
        # -------------------------------------------------

        taxable_income = money(
            tax_result[
                "chargeable_income"
            ]
            / Decimal("12")
        )

        # -------------------------------------------------
        # Total employee deductions
        # -------------------------------------------------

        total_employee_deductions = (

            employee_pension

            + nhf

            + nhis

            + staff_debit

            + loan_repayment

            + other_deductions

            + paye
        )

        total_employee_deductions = money(
            total_employee_deductions
        )

        # -------------------------------------------------
        # Net salary
        # -------------------------------------------------

        net_salary = (
            gross_salary
            - total_employee_deductions
        )

        net_salary = money(
            net_salary
        )

        # -------------------------------------------------
        # Create payroll item
        # -------------------------------------------------

        payroll_item = PayrollItem(

            payroll_run_id=(
                payroll_run.id
            ),

            employee_id=(
                employee.id
            ),

            # ---------------------------------------------
            # Earnings
            # ---------------------------------------------

            basic_salary=(
                basic_salary
            ),

            housing_allowance=(
                housing_allowance
            ),

            transport_allowance=(
                transport_allowance
            ),

            meal_allowance=(
                meal_allowance
            ),

            utility_allowance=(
                utility_allowance
            ),

            responsibility_allowance=(
                responsibility_allowance
            ),

            other_allowances=(
                other_allowances
            ),

            gross_salary=(
                gross_salary
            ),

            # ---------------------------------------------
            # Pension
            # ---------------------------------------------

            pensionable_emoluments=(
                pensionable_emoluments
            ),

            employee_pension=(
                employee_pension
            ),

            employer_pension=(
                employer_pension
            ),

            # ---------------------------------------------
            # Statutory deductions
            # ---------------------------------------------

            nhf=(
                nhf
            ),

            nhis=(
                nhis
            ),

            # ---------------------------------------------
            # Employee deductions
            # ---------------------------------------------

            staff_debit=(
                staff_debit
            ),

            loan_repayment=(
                loan_repayment
            ),

            other_deductions=(
                other_deductions
            ),

            # ---------------------------------------------
            # Tax
            # ---------------------------------------------

            taxable_income=(
                taxable_income
            ),

            paye=(
                paye
            ),

            # ---------------------------------------------
            # Net salary
            # ---------------------------------------------

            total_deductions=(
                total_employee_deductions
            ),

            net_salary=(
                net_salary
            ),
        )

        db.add(
            payroll_item
        )

        # -------------------------------------------------
        # Update payroll totals
        # -------------------------------------------------

        employee_count += 1

        total_gross += (
            gross_salary
        )

        total_paye += (
            paye
        )

        total_employee_pension += (
            employee_pension
        )

        total_employer_pension += (
            employer_pension
        )

        total_nhf += (
            nhf
        )

        total_nhis += (
            nhis
        )

        total_staff_debit += (
            staff_debit
        )

        total_loan_repayment += (
            loan_repayment
        )

        total_other_deductions += (
            other_deductions
        )

        total_deductions += (
            total_employee_deductions
        )

        total_net += (
            net_salary
        )

    # =====================================================
    # UPDATE PAYROLL RUN TOTALS
    # =====================================================

    payroll_run.employee_count = (
        employee_count
    )

    payroll_run.total_gross = money(
        total_gross
    )

    payroll_run.total_paye = money(
        total_paye
    )

    payroll_run.total_employee_pension = money(
        total_employee_pension
    )

    payroll_run.total_employer_pension = money(
        total_employer_pension
    )

    payroll_run.total_nhf = money(
        total_nhf
    )

    payroll_run.total_nhis = money(
        total_nhis
    )

    payroll_run.total_staff_debit = money(
        total_staff_debit
    )

    payroll_run.total_loan_repayment = money(
        total_loan_repayment
    )

    payroll_run.total_other_deductions = money(
        total_other_deductions
    )

    payroll_run.total_deductions = money(
        total_deductions
    )

    payroll_run.total_net = money(
        total_net
    )

    # =====================================================
    # SAVE
    # =====================================================

    db.commit()

    db.refresh(
        payroll_run
    )

    return payroll_run

# =====================================================
# PAYROLL VALIDATION
# =====================================================

def validate_payroll_run(
    db: Session,
    payroll_run_id: int
):
    """
    Validate a payroll run before approval.

    Returns a validation dictionary containing:
    - valid
    - errors
    - warnings
    """

    payroll_run = (
        db.query(PayrollRun)
        .filter(
            PayrollRun.id == payroll_run_id
        )
        .first()
    )

    if payroll_run is None:

        raise HTTPException(
            status_code=404,
            detail="Payroll run not found."
        )

    errors = []
    warnings = []

    # -------------------------------------------------
    # Payroll must contain employees
    # -------------------------------------------------

    if payroll_run.employee_count <= 0:

        errors.append(
            "Payroll run contains no employees."
        )

    # -------------------------------------------------
    # Get payroll items
    # -------------------------------------------------

    payroll_items = (
        db.query(PayrollItem)
        .filter(
            PayrollItem.payroll_run_id
            == payroll_run.id
        )
        .all()
    )

    if not payroll_items:

        errors.append(
            "Payroll run contains no payroll items."
        )

    # -------------------------------------------------
    # Check employee count
    # -------------------------------------------------

    if (
        payroll_run.employee_count
        != len(payroll_items)
    ):

        errors.append(
            "Payroll employee count does not "
            "match the number of payroll items."
        )

    # -------------------------------------------------
    # Recalculate totals from payroll items
    # -------------------------------------------------

    calculated_gross = Decimal("0.00")
    calculated_paye = Decimal("0.00")
    calculated_employee_pension = Decimal("0.00")
    calculated_employer_pension = Decimal("0.00")
    calculated_nhf = Decimal("0.00")
    calculated_nhis = Decimal("0.00")
    calculated_deductions = Decimal("0.00")
    calculated_net = Decimal("0.00")

    for item in payroll_items:

        calculated_gross += money(
            item.gross_salary
        )

        calculated_paye += money(
            item.paye
        )

        calculated_employee_pension += money(
            item.employee_pension
        )

        calculated_employer_pension += money(
            item.employer_pension
        )

        calculated_nhf += money(
            item.nhf
        )

        calculated_nhis += money(
            item.nhis
        )

        calculated_deductions += money(
            item.total_deductions
        )

        calculated_net += money(
            item.net_salary
        )

        # ---------------------------------------------
        # Employee-level reconciliation
        # ---------------------------------------------

        expected_net = money(
            money(item.gross_salary)
            - money(item.total_deductions)
        )

        if money(item.net_salary) != expected_net:

            errors.append(
                f"Payroll item {item.id}: "
                "net salary does not reconcile."
            )

    # -------------------------------------------------
    # Compare run totals
    # -------------------------------------------------

    if money(payroll_run.total_gross) != money(
        calculated_gross
    ):

        errors.append(
            "Payroll gross total does not reconcile "
            "with payroll items."
        )

    if money(payroll_run.total_paye) != money(
        calculated_paye
    ):

        errors.append(
            "PAYE total does not reconcile "
            "with payroll items."
        )

    if money(
        payroll_run.total_employee_pension
    ) != money(
        calculated_employee_pension
    ):

        errors.append(
            "Employee pension total does not "
            "reconcile with payroll items."
        )

    if money(
        payroll_run.total_employer_pension
    ) != money(
        calculated_employer_pension
    ):

        errors.append(
            "Employer pension total does not "
            "reconcile with payroll items."
        )

    if money(payroll_run.total_nhf) != money(
        calculated_nhf
    ):

        errors.append(
            "NHF total does not reconcile "
            "with payroll items."
        )

    if money(payroll_run.total_nhis) != money(
        calculated_nhis
    ):

        errors.append(
            "NHIS total does not reconcile "
            "with payroll items."
        )

    if money(payroll_run.total_deductions) != money(
        calculated_deductions
    ):

        errors.append(
            "Total deductions do not reconcile "
            "with payroll items."
        )

    if money(payroll_run.total_net) != money(
        calculated_net
    ):

        errors.append(
            "Net salary total does not reconcile "
            "with payroll items."
        )

    # -------------------------------------------------
    # Final result
    # -------------------------------------------------

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "payroll_run_id": payroll_run.id,
        "employee_count": len(payroll_items),
    }


# =====================================================
# PAYROLL LOCK CHECK
# =====================================================

def ensure_payroll_editable(
    payroll_run: PayrollRun
):
    """
    Prevent modification of finalized payrolls.

    Processed payrolls are permanently locked.
    """

    if payroll_run.status == "processed":

        raise HTTPException(
            status_code=400,
            detail=(
                "This payroll has already been processed "
                "and is locked. It cannot be modified."
            )
        )

    return True


# =====================================================
# APPROVE PAYROLL
# =====================================================

def approve_payroll(
    db: Session,
    payroll_run_id: int,
    approved_by: int
):
    """
    Approve a draft payroll run.

    Only draft payrolls can be approved.
    """

    payroll_run = (
        db.query(PayrollRun)
        .filter(
            PayrollRun.id == payroll_run_id
        )
        .first()
    )

    if payroll_run is None:

        raise HTTPException(
            status_code=404,
            detail="Payroll run not found."
        )

    # -------------------------------------------------
    # Status check
    # -------------------------------------------------

    if payroll_run.status != "draft":

        raise HTTPException(
            status_code=400,
            detail=(
                f"Payroll cannot be approved because "
                f"its current status is "
                f"'{payroll_run.status}'."
            )
        )

    # -------------------------------------------------
    # Validate approver
    # -------------------------------------------------

    from app.models.user import User

    approver = (
        db.query(User)
        .filter(
            User.id == approved_by
        )
        .first()
    )

    if approver is None:

        raise HTTPException(
            status_code=404,
            detail="Approving user not found."
        )

    # -------------------------------------------------
    # Validate payroll
    # -------------------------------------------------

    validation = validate_payroll_run(
        db,
        payroll_run_id
    )

    if not validation["valid"]:

        raise HTTPException(
            status_code=400,
            detail={
                "message": "Payroll validation failed.",
                "errors": validation["errors"]
            }
        )

    # -------------------------------------------------
    # Approve payroll
    # -------------------------------------------------

    from datetime import datetime, timezone

    payroll_run.status = "approved"

    payroll_run.approved_by = approved_by

    payroll_run.approved_at = datetime.now(
        timezone.utc
    )

    db.commit()

    db.refresh(
        payroll_run
    )

    return payroll_run


# =====================================================
# PAYROLL LOCK CHECK
# =====================================================

def ensure_payroll_editable(
    payroll_run: PayrollRun
):
    """
    Prevent modification of finalized payrolls.

    Draft and approved payrolls may still be handled
    according to their respective workflow rules.

    Processed payrolls are permanently locked.
    """

    if payroll_run.status == "processed":

        raise HTTPException(
            status_code=400,
            detail=(
                "This payroll has already been processed "
                "and is locked. It cannot be modified."
            )
        )

    return True

# =====================================================
# PROCESS PAYROLL
# =====================================================

def process_payroll(
    db: Session,
    payroll_run_id: int
):
    """
    Finalize an approved payroll.

    A processed payroll is considered locked.
    """

    payroll_run = (
        db.query(PayrollRun)
        .filter(
            PayrollRun.id == payroll_run_id
        )
        .first()
    )

    if payroll_run is None:

        raise HTTPException(
            status_code=404,
            detail="Payroll run not found."
        )

    # -------------------------------------------------
    # Must be approved first
    # -------------------------------------------------

    if payroll_run.status != "approved":

        raise HTTPException(
            status_code=400,
            detail=(
                "Payroll must be approved before "
                "it can be processed."
            )
        )

    # -------------------------------------------------
    # Final validation
    # -------------------------------------------------

    validation = validate_payroll_run(
        db,
        payroll_run_id
    )

    if not validation["valid"]:

        raise HTTPException(
            status_code=400,
            detail={
                "message": (
                    "Payroll validation failed "
                    "during processing."
                ),
                "errors": validation["errors"]
            }
        )

    # -------------------------------------------------
    # Process
    # -------------------------------------------------

    from datetime import datetime, timezone

    payroll_run.status = "processed"

    payroll_run.processed_at = datetime.now(
        timezone.utc
    )

    db.commit()

    db.refresh(
        payroll_run
    )

    return payroll_run