from decimal import Decimal

from app.database.connection import SessionLocal
from app.models.employee import Employee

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


db = SessionLocal()


try:

    employees = (
        db.query(Employee)
        .filter(
            Employee.is_active == True
        )
        .order_by(
            Employee.id
        )
        .all()
    )

    print()
    print("=" * 70)
    print("PAYE INTEGRATION TEST")
    print("=" * 70)

    for employee in employees:

        compensation = get_active_compensation(
            db,
            employee.id
        )

        print()
        print(
            f"{employee.staff_no} - "
            f"{employee.first_name} "
            f"{employee.last_name}"
        )

        if compensation is None:

            print(
                "NO ACTIVE COMPENSATION"
            )

            continue

        # ---------------------------------------------
        # Monthly salary components
        # ---------------------------------------------

        basic = Decimal(
            str(compensation.basic_salary or 0)
        )

        housing = Decimal(
            str(compensation.housing_allowance or 0)
        )

        transport = Decimal(
            str(compensation.transport_allowance or 0)
        )

        meal = Decimal(
            str(compensation.meal_allowance or 0)
        )

        utility = Decimal(
            str(compensation.utility_allowance or 0)
        )

        responsibility = Decimal(
            str(
                compensation.responsibility_allowance
                or 0
            )
        )

        other = Decimal(
            str(
                compensation.other_allowances
                or 0
            )
        )

        # ---------------------------------------------
        # Gross salary
        # ---------------------------------------------

        gross = (
            basic
            + housing
            + transport
            + meal
            + utility
            + responsibility
            + other
        )

        # ---------------------------------------------
        # Pension
        # ---------------------------------------------

        pension = calculate_pension(
            basic,
            housing,
            transport
        )

        pensionable = Decimal(
            str(
                pension[
                    "pensionable_emoluments"
                ]
            )
        )

        employee_pension = Decimal(
            str(
                pension[
                    "employee_pension"
                ]
            )
        )

        # ---------------------------------------------
        # NHF
        # ---------------------------------------------

        nhf = Decimal(
            str(
                calculate_nhf(
                    basic
                )
            )
        )

        # ---------------------------------------------
        # NHIS
        # ---------------------------------------------

        nhis = Decimal(
            str(
                calculate_nhis(
                    basic
                )
            )
        )

        # ---------------------------------------------
        # Annualised values
        # ---------------------------------------------

        annual_gross = (
            gross * Decimal("12")
        )

        annual_pension = (
            employee_pension
            * Decimal("12")
        )

        annual_nhf = (
            nhf * Decimal("12")
        )

        annual_nhis = (
            nhis * Decimal("12")
        )

        # ---------------------------------------------
        # Tax engine
        # ---------------------------------------------

        tax_result = calculate_monthly_paye(

            annual_gross_income=(
                annual_gross
            ),

            employee_pension=(
                annual_pension
            ),

            nhf=(
                annual_nhf
            ),

            nhis=(
                annual_nhis
            ),
        )

        # ---------------------------------------------
        # Results
        # ---------------------------------------------

        print(
            f"Gross:              {gross:.2f}"
        )

        print(
            f"Pensionable:        {pensionable:.2f}"
        )

        print(
            f"Employee Pension:   {employee_pension:.2f}"
        )

        print(
            f"NHF:                {nhf:.2f}"
        )

        print(
            f"NHIS:               {nhis:.2f}"
        )

        print(
            f"Chargeable Annual:  "
            f"{tax_result['chargeable_income']:.2f}"
        )

        print(
            f"Annual PAYE:        "
            f"{tax_result['annual_tax']:.2f}"
        )

        print(
            f"Monthly PAYE:       "
            f"{tax_result['monthly_paye']:.2f}"
        )

    print()
    print("=" * 70)
    print("PAYE INTEGRATION TEST COMPLETE")
    print("=" * 70)


finally:

    db.close()