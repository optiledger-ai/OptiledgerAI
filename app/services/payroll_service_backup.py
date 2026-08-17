from decimal import Decimal, ROUND_HALF_UP

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.employee import Employee
from app.models.payroll import PayrollRun, PayrollItem
from app.services.compensation_service import (
    get_active_compensation,
)
from app.services.statutory_service import (
    calculate_pension,
    calculate_nhf,
    calculate_nhis,
)


# =====================================================
# MONEY UTILITY
# =====================================================

def money(value) -> Decimal:
    """
    Convert a value to Decimal and round to two
    decimal places using normal financial rounding.
    """

    return Decimal(
        str(value or 0)
    ).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )


# =====================================================
# PAYE
# =====================================================

def calculate_paye(
    taxable_income,
) -> Decimal:
    """
    PAYE calculation placeholder.

    The Nigerian PAYE tax engine will be connected
    here later.

    Until the tax engine is connected, PAYE is zero.
    """

    return Decimal("0.00")


# =====================================================
# CREATE PAYROLL RUN
# =====================================================

def create_payroll_run(
    db: Session,
    year: int,
    month: int,
    employee_ids=None,
):

    # -------------------------------------------------
    # Validate month
    # -------------------------------------------------

    if month < 1 or month > 12:

        raise HTTPException(
            status_code=400,
            detail="Payroll month must be between 1 and 12.",
        )

    # -------------------------------------------------
    # Check whether payroll already exists
    # -------------------------------------------------

    existing_run = (
        db.query(PayrollRun)
        .filter(
            PayrollRun.period_year == year,
            PayrollRun.period_month == month,
        )
        .first()
    )

    if existing_run:

        raise HTTPException(
            status_code=400,
            detail=(
                f"Payroll for {month}/{year} "
                "already exists."
            ),
        )

    # -------------------------------------------------
    # Get active employees
    # -------------------------------------------------

    employees_query = (
        db.query(Employee)
        .filter(
            Employee.is_active == True,
        )
    )

    # -------------------------------------------------
    # Optional employee filter
    #
    # Used for controlled testing.
    #
    # Normal production call:
    # create_payroll_run(db, year, month)
    #
    # Controlled test:
    # create_payroll_run(
    #     db,
    #     year,
    #     month,
    #     employee_ids=[1, 9]
    # )
    # -------------------------------------------------

    if employee_ids is not None:

        employees_query = employees_query.filter(
            Employee.id.in_(employee_ids)
        )

    # -------------------------------------------------
    # Order employees
    # -------------------------------------------------

    employees = (
        employees_query
        .order_by(
            Employee.last_name,
            Employee.first_name,
        )
        .all()
    )

    # -------------------------------------------------
    # Validate employees
    # -------------------------------------------------

    if not employees:

        raise HTTPException(
            status_code=400,
            detail="There are no active employees.",
        )

    # -------------------------------------------------
    # Validate requested employee IDs
    # -------------------------------------------------

    if employee_ids is not None:

        found_employee_ids = {
            employee.id
            for employee in employees
        }

        requested_employee_ids = set(
            employee_ids
        )

        missing_employee_ids = (
            requested_employee_ids
            - found_employee_ids
        )

        if missing_employee_ids:

            raise HTTPException(
                status_code=400,
                detail=(
                    "The following employee IDs "
                    "were not found among active "
                    "employees: "
                    + ", ".join(
                        str(employee_id)
                        for employee_id in sorted(
                            missing_employee_ids
                        )
                    )
                ),
            )

    # -------------------------------------------------
    # Validate compensation BEFORE creating payroll
    #
    # This prevents an incomplete payroll run from
    # being created.
    # -------------------------------------------------

    employees_without_compensation = []

    compensation_records = {}

    for employee in employees:

        compensation = get_active_compensation(
            db,
            employee.id,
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
            ),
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
        # Get previously validated compensation
        # -------------------------------------------------

        compensation = compensation_records[
            employee.id
        ]

        # -------------------------------------------------
        # Compensation components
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

        gross_salary = money(
            basic_salary
            + housing_allowance
            + transport_allowance
            + meal_allowance
            + utility_allowance
            + responsibility_allowance
            + other_allowances
        )

        # -------------------------------------------------
        # Pension
        #
        # Pensionable emoluments are calculated by the
        # statutory service.
        # -------------------------------------------------

        pension_result = calculate_pension(
            basic_salary,
            housing_allowance,
            transport_allowance,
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
        # -------------------------------------------------

        nhf = money(
            calculate_nhf(
                basic_salary
            )
        )

        # -------------------------------------------------
        # NHIS
        # -------------------------------------------------

        nhis = money(
            calculate_nhis(
                basic_salary
            )
        )

        # -------------------------------------------------
        # Employee-specific deductions
        #
        # These will be connected to their respective
        # modules later.
        # -------------------------------------------------

        staff_debit = Decimal("0.00")

        loan_repayment = Decimal("0.00")

        other_deductions = Decimal("0.00")

        # -------------------------------------------------
        # Taxable income
        # -------------------------------------------------

        taxable_income = money(
            gross_salary
            - employee_pension
            - nhf
            - nhis
        )

        if taxable_income < Decimal("0.00"):

            taxable_income = Decimal("0.00")

        # -------------------------------------------------
        # PAYE
        # -------------------------------------------------

        paye = money(
            calculate_paye(
                taxable_income
            )
        )

        # -------------------------------------------------
        # Total employee deductions
        # -------------------------------------------------

        total_employee_deductions = money(
            employee_pension
            + nhf
            + nhis
            + staff_debit
            + loan_repayment
            + other_deductions
            + paye
        )

        # -------------------------------------------------
        # Net salary
        # -------------------------------------------------

        net_salary = money(
            gross_salary
            - total_employee_deductions
        )

        # -------------------------------------------------
        # Create payroll item
        # -------------------------------------------------

        payroll_item = PayrollItem(

            payroll_run_id=payroll_run.id,

            employee_id=employee.id,

            # Earnings

            basic_salary=basic_salary,

            housing_allowance=housing_allowance,

            transport_allowance=transport_allowance,

            meal_allowance=meal_allowance,

            utility_allowance=utility_allowance,

            responsibility_allowance=(
                responsibility_allowance
            ),

            other_allowances=(
                other_allowances
            ),

            gross_salary=gross_salary,

            # Pension

            pensionable_emoluments=(
                pensionable_emoluments
            ),

            employee_pension=(
                employee_pension
            ),

            employer_pension=(
                employer_pension
            ),

            # Statutory deductions

            nhf=nhf,

            nhis=nhis,

            # Other deductions

            staff_debit=staff_debit,

            loan_repayment=loan_repayment,

            other_deductions=(
                other_deductions
            ),

            # Tax

            taxable_income=(
                taxable_income
            ),

            paye=paye,

            # Total deductions

            total_deductions=(
                total_employee_deductions
            ),

            # Net

            net_salary=net_salary,
        )

        db.add(
            payroll_item
        )

        # -------------------------------------------------
        # Update totals
        # -------------------------------------------------

        employee_count += 1

        total_gross += gross_salary

        total_paye += paye

        total_employee_pension += (
            employee_pension
        )

        total_employer_pension += (
            employer_pension
        )

        total_nhf += nhf

        total_nhis += nhis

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

        total_net += net_salary

    # -------------------------------------------------
    # Update payroll run totals
    # -------------------------------------------------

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

    # -------------------------------------------------
    # Save
    # -------------------------------------------------

    db.commit()

    db.refresh(
        payroll_run
    )

    return payroll_run