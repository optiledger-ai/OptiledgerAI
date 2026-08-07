from sqlalchemy.orm import Session
from sqlalchemy import or_
from fastapi import HTTPException

from app.models.employee import Employee
from app.schemas.employee import EmployeeCreate


# =====================================================
# GET ALL ACTIVE EMPLOYEES
# =====================================================

def get_all_employees(db: Session):

    return (
        db.query(Employee)
        .filter(Employee.is_active == True)
        .order_by(Employee.last_name, Employee.first_name)
        .all()
    )


# =====================================================
# GET EMPLOYEE BY ID
# =====================================================

def get_employee_by_id(db: Session, employee_id: int):

    employee = (
        db.query(Employee)
        .filter(
            Employee.id == employee_id,
            Employee.is_active == True
        )
        .first()
    )

    if employee is None:

        raise HTTPException(
            status_code=404,
            detail="Employee not found."
        )

    return employee


# =====================================================
# CREATE EMPLOYEE
# =====================================================

def create_employee(
    db: Session,
    employee: EmployeeCreate
):

    existing_employee = (
        db.query(Employee)
        .filter(
            or_(
                Employee.staff_no == employee.staff_no,
                Employee.email == employee.email
            )
        )
        .first()
    )

    if existing_employee:

        if existing_employee.staff_no == employee.staff_no:

            raise HTTPException(
                status_code=400,
                detail="Staff Number already exists."
            )

        if existing_employee.email == employee.email:

            raise HTTPException(
                status_code=400,
                detail="Email already exists."
            )

    db_employee = Employee(

        staff_no=employee.staff_no,
        first_name=employee.first_name,
        last_name=employee.last_name,
        email=employee.email,
        department=employee.department,
        designation=employee.designation,
        annual_salary=employee.annual_salary,
        tax_id=employee.tax_id,

        is_active=True

    )

    db.add(db_employee)

    db.commit()

    db.refresh(db_employee)

    return db_employee


# =====================================================
# UPDATE EMPLOYEE
# =====================================================

def update_employee(
    db: Session,
    employee_id: int,
    employee_data: EmployeeCreate
):

    employee = get_employee_by_id(
        db,
        employee_id
    )

    duplicate = (
        db.query(Employee)
        .filter(
            Employee.id != employee_id,
            Employee.is_active == True,
            or_(
                Employee.staff_no == employee_data.staff_no,
                Employee.email == employee_data.email
            )
        )
        .first()
    )

    if duplicate:

        if duplicate.staff_no == employee_data.staff_no:

            raise HTTPException(
                status_code=400,
                detail="Staff Number already exists."
            )

        if duplicate.email == employee_data.email:

            raise HTTPException(
                status_code=400,
                detail="Email already exists."
            )

    employee.staff_no = employee_data.staff_no
    employee.first_name = employee_data.first_name
    employee.last_name = employee_data.last_name
    employee.email = employee_data.email
    employee.department = employee_data.department
    employee.designation = employee_data.designation
    employee.annual_salary = employee_data.annual_salary
    employee.tax_id = employee_data.tax_id

    db.commit()

    db.refresh(employee)

    return employee


# =====================================================
# SOFT DELETE EMPLOYEE
# =====================================================

def soft_delete_employee(
    db: Session,
    employee_id: int
):

    employee = get_employee_by_id(
        db,
        employee_id
    )

    employee.is_active = False

    db.commit()

    return {
        "message": "Employee deleted successfully."
    }
