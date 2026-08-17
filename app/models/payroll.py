from sqlalchemy import (
    Column,
    Integer,
    String,
    Numeric,
    ForeignKey,
    DateTime,
    Boolean,
    UniqueConstraint
)

from sqlalchemy.sql import func

from app.database.connection import Base


# =====================================================
# PAYROLL RUN
# =====================================================

class PayrollRun(Base):

    __tablename__ = "payroll_runs"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    period_year = Column(
        Integer,
        nullable=False
    )

    period_month = Column(
        Integer,
        nullable=False
    )

    status = Column(
        String,
        nullable=False,
        default="draft"
    )

    approved_by = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=True
    )

    approved_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    validated_by = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=True
    )

    validated_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    employee_count = Column(
        Integer,
        nullable=False,
        default=0
    )

    total_gross = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    total_paye = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    total_employee_pension = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    total_employer_pension = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    total_nhf = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    total_nhis = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    total_staff_debit = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    total_loan_repayment = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    total_other_deductions = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    total_deductions = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    total_net = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    processed_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    __table_args__ = (
        UniqueConstraint(
            "period_year",
            "period_month",
            name="uq_payroll_period"
        ),
    )


# =====================================================
# EMPLOYEE COMPENSATION
# =====================================================

class EmployeeCompensation(Base):

    __tablename__ = "employee_compensations"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    employee_id = Column(
        Integer,
        ForeignKey(
            "employees.id"
        ),
        nullable=False,
        index=True
    )

    effective_from = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    effective_to = Column(
        DateTime(timezone=True),
        nullable=True
    )

    basic_salary = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    housing_allowance = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    transport_allowance = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    meal_allowance = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    utility_allowance = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    responsibility_allowance = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    other_allowances = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    is_active = Column(
        Boolean,
        nullable=False,
        default=True
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )


# =====================================================
# PAYROLL ITEM
# =====================================================

class PayrollItem(Base):

    __tablename__ = "payroll_items"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    payroll_run_id = Column(
        Integer,
        ForeignKey(
            "payroll_runs.id"
        ),
        nullable=False,
        index=True
    )

    employee_id = Column(
        Integer,
        ForeignKey(
            "employees.id"
        ),
        nullable=False,
        index=True
    )

    # -------------------------------------------------
    # Earnings
    # -------------------------------------------------

    basic_salary = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    housing_allowance = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    transport_allowance = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    meal_allowance = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    utility_allowance = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    responsibility_allowance = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    other_allowances = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    gross_salary = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    # -------------------------------------------------
    # Pension
    # -------------------------------------------------

    pensionable_emoluments = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    employee_pension = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    employer_pension = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    # -------------------------------------------------
    # Statutory deductions
    # -------------------------------------------------

    nhf = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    nhis = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    # -------------------------------------------------
    # Employee-specific deductions
    # -------------------------------------------------

    staff_debit = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    loan_repayment = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    other_deductions = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    # -------------------------------------------------
    # Tax
    # -------------------------------------------------

    taxable_income = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    paye = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    # -------------------------------------------------
    # Net salary
    # -------------------------------------------------

    total_deductions = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    net_salary = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    __table_args__ = (
        UniqueConstraint(
            "payroll_run_id",
            "employee_id",
            name="uq_payroll_employee"
        ),
    )