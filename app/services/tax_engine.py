from decimal import Decimal, ROUND_HALF_UP


# ============================================================
# MONEY
# ============================================================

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


# ============================================================
# NIGERIA TAX ACT 2025
# INDIVIDUAL INCOME TAX BANDS
# EFFECTIVE FROM 1 JANUARY 2026
# ============================================================

TAX_BANDS = [
    # (band amount, tax rate)

    (
        Decimal("800000"),
        Decimal("0.00")
    ),

    (
        Decimal("2200000"),
        Decimal("0.15")
    ),

    (
        Decimal("9000000"),
        Decimal("0.18")
    ),

    (
        Decimal("13000000"),
        Decimal("0.21")
    ),

    (
        Decimal("25000000"),
        Decimal("0.23")
    ),

    (
        None,
        Decimal("0.25")
    ),
]


# ============================================================
# RENT RELIEF
# ============================================================

MAX_RENT_RELIEF = Decimal("500000")

RENT_RELIEF_RATE = Decimal("0.20")


def calculate_rent_relief(
    annual_rent
) -> Decimal:
    """
    Calculate rent relief under the Nigeria Tax Act 2025.

    Relief = 20% of annual rent paid,
    subject to a maximum of ₦500,000.
    """

    annual_rent = money(
        annual_rent
    )

    if annual_rent <= 0:
        return Decimal("0.00")

    relief = (
        annual_rent
        * RENT_RELIEF_RATE
    )

    if relief > MAX_RENT_RELIEF:
        relief = MAX_RENT_RELIEF

    return money(
        relief
    )


# ============================================================
# TAXABLE / CHARGEABLE INCOME
# ============================================================

def calculate_chargeable_income(
    annual_gross_income,
    employee_pension=0,
    nhf=0,
    nhis=0,
    mortgage_interest=0,
    life_assurance_premium=0,
    annual_rent=0
) -> dict:
    """
    Calculate chargeable income after eligible deductions.

    Eligible deductions currently modelled:

    - Employee pension contribution
    - NHF contribution
    - NHIS contribution
    - Qualifying mortgage interest
    - Life assurance / qualifying annuity premium
    - Rent relief

    The function deliberately does not accept an unrestricted
    'other relief' amount. Additional deductions should only be
    introduced after their tax treatment has been established.
    """

    annual_gross_income = money(
        annual_gross_income
    )

    employee_pension = money(
        employee_pension
    )

    nhf = money(
        nhf
    )

    nhis = money(
        nhis
    )

    mortgage_interest = money(
        mortgage_interest
    )

    life_assurance_premium = money(
        life_assurance_premium
    )

    annual_rent = money(
        annual_rent
    )

    # --------------------------------------------------------
    # Rent relief
    # --------------------------------------------------------

    rent_relief = calculate_rent_relief(
        annual_rent
    )

    # --------------------------------------------------------
    # Total eligible deductions
    # --------------------------------------------------------

    total_deductions = (
        employee_pension
        + nhf
        + nhis
        + mortgage_interest
        + life_assurance_premium
        + rent_relief
    )

    # --------------------------------------------------------
    # Chargeable income cannot be negative
    # --------------------------------------------------------

    chargeable_income = (
        annual_gross_income
        - total_deductions
    )

    if chargeable_income < 0:
        chargeable_income = Decimal("0.00")

    chargeable_income = money(
        chargeable_income
    )

    return {
        "annual_gross_income": annual_gross_income,
        "employee_pension": employee_pension,
        "nhf": nhf,
        "nhis": nhis,
        "mortgage_interest": mortgage_interest,
        "life_assurance_premium": life_assurance_premium,
        "annual_rent": annual_rent,
        "rent_relief": rent_relief,
        "total_deductions": money(
            total_deductions
        ),
        "chargeable_income": chargeable_income,
    }


# ============================================================
# ANNUAL TAX
# ============================================================

def calculate_annual_tax(
    chargeable_income
) -> Decimal:
    """
    Calculate annual personal income tax using the
    Nigeria Tax Act 2025 progressive tax bands.
    """

    chargeable_income = money(
        chargeable_income
    )

    if chargeable_income <= 0:
        return Decimal("0.00")

    remaining_income = (
        chargeable_income
    )

    tax = Decimal("0.00")

    for band_amount, rate in TAX_BANDS:

        # ----------------------------------------------------
        # Final / unlimited band
        # ----------------------------------------------------

        if band_amount is None:

            tax += (
                remaining_income
                * rate
            )

            break

        # ----------------------------------------------------
        # Determine income falling into this band
        # ----------------------------------------------------

        taxable_in_band = min(
            remaining_income,
            band_amount
        )

        tax += (
            taxable_in_band
            * rate
        )

        remaining_income -= (
            taxable_in_band
        )

        if remaining_income <= 0:
            break

    return money(
        tax
    )


# ============================================================
# COMPLETE ANNUAL PAYE CALCULATION
# ============================================================

def calculate_annual_paye(
    annual_gross_income,
    employee_pension=0,
    nhf=0,
    nhis=0,
    mortgage_interest=0,
    life_assurance_premium=0,
    annual_rent=0
) -> dict:
    """
    Complete annual PAYE calculation.

    Returns a detailed calculation breakdown.
    """

    calculation = calculate_chargeable_income(
        annual_gross_income=annual_gross_income,
        employee_pension=employee_pension,
        nhf=nhf,
        nhis=nhis,
        mortgage_interest=mortgage_interest,
        life_assurance_premium=life_assurance_premium,
        annual_rent=annual_rent,
    )

    annual_tax = calculate_annual_tax(
        calculation[
            "chargeable_income"
        ]
    )

    calculation[
        "annual_tax"
    ] = annual_tax

    return calculation


# ============================================================
# MONTHLY PAYE
# ============================================================

def calculate_monthly_paye(
    annual_gross_income,
    employee_pension=0,
    nhf=0,
    nhis=0,
    mortgage_interest=0,
    life_assurance_premium=0,
    annual_rent=0
) -> dict:
    """
    Calculate annual PAYE and convert the result to
    a monthly PAYE amount.

    This function annualises the employee's income and
    eligible deductions before applying the progressive
    annual tax bands.
    """

    annual_result = calculate_annual_paye(
        annual_gross_income=annual_gross_income,
        employee_pension=employee_pension,
        nhf=nhf,
        nhis=nhis,
        mortgage_interest=mortgage_interest,
        life_assurance_premium=life_assurance_premium,
        annual_rent=annual_rent,
    )

    annual_tax = annual_result[
        "annual_tax"
    ]

    monthly_tax = (
        annual_tax
        / Decimal("12")
    )

    annual_result[
        "monthly_paye"
    ] = money(
        monthly_tax
    )

    return annual_result
