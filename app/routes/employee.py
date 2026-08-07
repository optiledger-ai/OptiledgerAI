from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.connection import get_db

from app.schemas.employee import (
    EmployeeCreate,
    EmployeeResponse
)

from app.services.employee_service import (
    get_all_employees,
    create_employee,
    update_employee,
    soft_delete_employee
)

router = APIRouter(
    prefix="/employees",
    tags=["Employees"]
)


# =====================================================
# GET ALL EMPLOYEES
# =====================================================

@router.get(
    "/",
    response_model=list[EmployeeResponse]
)
def list_employees(
    db: Session = Depends(get_db)
):

    return get_all_employees(db)


# =====================================================
# CREATE EMPLOYEE
# =====================================================

@router.post(
    "/",
    response_model=EmployeeResponse,
    status_code=201
)
def add_employee(
    employee: EmployeeCreate,
    db: Session = Depends(get_db)
):

    return create_employee(
        db,
        employee
    )


# =====================================================
# UPDATE EMPLOYEE
# =====================================================

@router.put(
    "/{employee_id}",
    response_model=EmployeeResponse
)
def edit_employee(
    employee_id: int,
    employee: EmployeeCreate,
    db: Session = Depends(get_db)
):

    return update_employee(
        db,
        employee_id,
        employee
    )


# =====================================================
# SOFT DELETE EMPLOYEE
# =====================================================

@router.delete(
    "/{employee_id}"
)
def delete_employee(
    employee_id: int,
    db: Session = Depends(get_db)
):

    return soft_delete_employee(
        db,
        employee_id
    )
