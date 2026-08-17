from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.connection import get_db

from app.schemas.compensation import (
    EmployeeCompensationCreate,
    EmployeeCompensationResponse
)

from app.services.compensation_service import (
    get_active_compensation,
    get_compensation_by_id,
    create_compensation,
    update_compensation,
    deactivate_compensation
)


router = APIRouter(
    prefix="/compensations",
    tags=["Employee Compensation"]
)


# =====================================================
# GET ACTIVE EMPLOYEE COMPENSATION
# =====================================================

@router.get(
    "/employee/{employee_id}",
    response_model=EmployeeCompensationResponse
)
def get_employee_compensation(
    employee_id: int,
    db: Session = Depends(get_db)
):

    return get_active_compensation(
        db,
        employee_id
    )


# =====================================================
# GET COMPENSATION BY ID
# =====================================================

@router.get(
    "/{compensation_id}",
    response_model=EmployeeCompensationResponse
)
def get_compensation(
    compensation_id: int,
    db: Session = Depends(get_db)
):

    return get_compensation_by_id(
        db,
        compensation_id
    )


# =====================================================
# CREATE COMPENSATION
# =====================================================

@router.post(
    "/",
    response_model=EmployeeCompensationResponse
)
def add_compensation(
    compensation: EmployeeCompensationCreate,
    db: Session = Depends(get_db)
):

    return create_compensation(
        db,
        compensation
    )


# =====================================================
# UPDATE COMPENSATION
# =====================================================

@router.put(
    "/{compensation_id}",
    response_model=EmployeeCompensationResponse
)
def edit_compensation(
    compensation_id: int,
    compensation: EmployeeCompensationCreate,
    db: Session = Depends(get_db)
):

    return update_compensation(
        db,
        compensation_id,
        compensation
    )


# =====================================================
# DEACTIVATE COMPENSATION
# =====================================================

@router.delete(
    "/{compensation_id}"
)
def delete_compensation(
    compensation_id: int,
    db: Session = Depends(get_db)
):

    return deactivate_compensation(
        db,
        compensation_id
    )
