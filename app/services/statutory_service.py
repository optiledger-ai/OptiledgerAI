from decimal import Decimal


PENSION_EMPLOYEE_RATE = Decimal("0.08")
PENSION_EMPLOYER_RATE = Decimal("0.10")

NHF_RATE = Decimal("0.025")
NHIS_RATE = Decimal("0.05")


def calculate_pension(
    basic_salary,
    housing_allowance,
    transport_allowance
):
    """
    Calculate employee and employer pension contributions.

    Pensionable emoluments are:
        Basic Salary
        + Housing Allowance
        + Transport Allowance

    Employee contribution: 8%
    Employer contribution: 10%
    """

    basic = Decimal(str(basic_salary or 0))
    housing = Decimal(str(housing_allowance or 0))
    transport = Decimal(str(transport_allowance or 0))

    pensionable_emoluments = (
        basic +
        housing +
        transport
    )

    employee_pension = (
        pensionable_emoluments *
        PENSION_EMPLOYEE_RATE
    )

    employer_pension = (
        pensionable_emoluments *
        PENSION_EMPLOYER_RATE
    )

    return {
        "pensionable_emoluments": pensionable_emoluments,
        "employee_pension": employee_pension,
        "employer_pension": employer_pension
    }


def calculate_nhf(basic_salary):
    """
    Calculate NHF contribution.

    NHF = 2.5% of Basic Salary.
    """

    basic = Decimal(str(basic_salary or 0))

    return basic * NHF_RATE


def calculate_nhis(basic_salary):
    """
    Calculate NHIS contribution.

    NHIS = 5% of Basic Salary.
    """

    basic = Decimal(str(basic_salary or 0))

    return basic * NHIS_RATE
