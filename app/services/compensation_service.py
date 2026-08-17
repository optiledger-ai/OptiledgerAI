from datetime import datetime

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.employee import Employee
from app.models.payroll import EmployeeCompensation
from app.schemas.compensation import EmployeeCompensationCreate


# =====================================================
# GET ACTIVE COMPENSATION
# =====================================================

def get_active_compensation(
    db: Session,
    employee_id: int
):

    compensation = (
        db.query(EmployeeCompensation)
        .filter(
            EmployeeCompensation.employee_id == employee_id,
            EmployeeCompensation.is_active == True
        )
        .order_by(
            EmployeeCompensation.effective_from.desc()
        )
        .first()
    )

    return compensation


# =====================================================
# GET COMPENSATION BY ID
# =====================================================

def get_compensation_by_id(
    db: Session,
    compensation_id: int
):

    compensation = (
        db.query(EmployeeCompensation)
        .filter(
            EmployeeCompensation.id == compensation_id
        )
        .first()
    )

    if compensation is None:

        raise HTTPException(
            status_code=404,
            detail="Compensation record not found."
        )

    return compensation


# =====================================================
# CREATE COMPENSATION
# =====================================================

def create_compensation(
    db: Session,
    compensation_data: EmployeeCompensationCreate
):

    # -------------------------------------------------
    # Check employee
    # -------------------------------------------------

    employee = (
        db.query(Employee)
        .filter(
            Employee.id == compensation_data.employee_id,
            Employee.is_active == True
        )
        .first()
    )

    if employee is None:

        raise HTTPException(
            status_code=404,
            detail="Active employee not found."
        )


    # -------------------------------------------------
    # Check effective date
    # -------------------------------------------------

    if compensation_data.effective_to:

        if (
            compensation_data.effective_to
            <= compensation_data.effective_from
        ):

            raise HTTPException(
                status_code=400,
                detail=(
                    "Effective To must be later "
                    "than Effective From."
                )
            )


    # -------------------------------------------------
    # Deactivate previous compensation
    # -------------------------------------------------

    previous_records = (
        db.query(EmployeeCompensation)
        .filter(
            EmployeeCompensation.employee_id
            == compensation_data.employee_id,
            EmployeeCompensation.is_active == True
        )
        .all()
    )


    for record in previous_records:

        record.is_active = False

        if record.effective_to is None:

            record.effective_to = (
                compensation_data.effective_from
            )


    # -------------------------------------------------
    # Create new compensation
    # -------------------------------------------------

    compensation = EmployeeCompensation(

        employee_id=compensation_data.employee_id,

        effective_from=(
            compensation_data.effective_from
        ),

        effective_to=(
            compensation_data.effective_to
        ),

        basic_salary=(
            compensation_data.basic_salary
        ),

        housing_allowance=(
            compensation_data.housing_allowance
        ),

        transport_allowance=(
            compensation_data.transport_allowance
        ),

        meal_allowance=(
            compensation_data.meal_allowance
        ),

        utility_allowance=(
            compensation_data.utility_allowance
        ),

        responsibility_allowance=(
            compensation_data.responsibility_allowance
        ),

        other_allowances=(
            compensation_data.other_allowances
        ),

        is_active=True

    )


    db.add(
        compensation
    )

    db.commit()

    db.refresh(
        compensation
    )

    return compensation


# =====================================================
# UPDATE COMPENSATION
# =====================================================

def update_compensation(
    db: Session,
    compensation_id: int,
    compensation_data: EmployeeCompensationCreate
):

    compensation = get_compensation_by_id(
        db,
        compensation_id
    )


    # -------------------------------------------------
    # Check employee
    # -------------------------------------------------

    employee = (
        db.query(Employee)
        .filter(
            Employee.id == compensation_data.employee_id,
            Employee.is_active == True
        )
        .first()
    )


    if employee is None:

        raise HTTPException(
            status_code=404,
            detail="Active employee not found."
        )


    # -------------------------------------------------
    # Validate dates
    # -------------------------------------------------

    if compensation_data.effective_to:

        if (
            compensation_data.effective_to
            <= compensation_data.effective_from
        ):

            raise HTTPException(
                status_code=400,
                detail=(
                    "Effective To must be later "
                    "than Effective From."
                )
            )


    # -------------------------------------------------
    # Update fields
    # -------------------------------------------------

    compensation.employee_id = (
        compensation_data.employee_id
    )

    compensation.effective_from = (
        compensation_data.effective_from
    )

    compensation.effective_to = (
        compensation_data.effective_to
    )

    compensation.basic_salary = (
        compensation_data.basic_salary
    )

    compensation.housing_allowance = (
        compensation_data.housing_allowance
    )

    compensation.transport_allowance = (
        compensation_data.transport_allowance
    )

    compensation.meal_allowance = (
        compensation_data.meal_allowance
    )

    compensation.utility_allowance = (
        compensation_data.utility_allowance
    )

    compensation.responsibility_allowance = (
        compensation_data.responsibility_allowance
    )

    compensation.other_allowances = (
        compensation_data.other_allowances
    )


    db.commit()

    db.refresh(
        compensation
    )

    return compensation


# =====================================================
# DEACTIVATE COMPENSATION
# =====================================================

def deactivate_compensation(
    db: Session,
    compensation_id: int
):

    compensation = get_compensation_by_id(
        db,
        compensation_id
    )


    compensation.is_active = False


    if compensation.effective_to is None:

        compensation.effective_to = datetime.now(
            compensation.effective_from.tzinfo
        )


    db.commit()

    db.refresh(
        compensation
    )


    return {
        "message": (
            "Compensation record "
            "deactivated successfully."
        )
    }


# =====================================================
# CALCULATE GROSS SALARY
# =====================================================

def calculate_gross_salary(
    compensation: EmployeeCompensation
):

    return (
        compensation.basic_salary
        + compensation.housing_allowance
        + compensation.transport_allowance
        + compensation.meal_allowance
        + compensation.utility_allowance
        + compensation.responsibility_allowance
        + compensation.other_allowances
    )


# =====================================================
# CALCULATE PENSIONABLE EMOLUMENTS
# =====================================================

def calculate_pensionable_emoluments(
    compensation: EmployeeCompensation
):

    return (
        compensation.basic_salary
        + compensation.housing_allowance
        + compensation.transport_allowance
    )
