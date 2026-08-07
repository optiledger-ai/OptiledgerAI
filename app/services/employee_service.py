from sqlalchemy.orm import Session

from app.models.employee import Employee
from app.schemas.employee import EmployeeCreate


def get_all_employees(db: Session):
    return (
        db.query(Employee)
        .order_by(Employee.last_name)
        .all()
    )


def get_employee_by_id(db: Session, employee_id: int):
    return (
        db.query(Employee)
        .filter(Employee.id == employee_id)
        .first()
    )


def create_employee(
    db: Session,
    employee: EmployeeCreate
):

    db_employee = Employee(
        staff_no=employee.staff_no,
        first_name=employee.first_name,
        last_name=employee.last_name,
        email=employee.email,
        department=employee.department,
        designation=employee.designation,
        annual_salary=employee.annual_salary,
        tax_id=employee.tax_id
    )

    db.add(db_employee)
    db.commit()
    db.refresh(db_employee)

    return db_employee


def update_employee(
    db: Session,
    employee_id: int,
    employee: EmployeeCreate
):

    db_employee = (
        db.query(Employee)
        .filter(Employee.id == employee_id)
        .first()
    )

    if not db_employee:
        return None

    db_employee.staff_no = employee.staff_no
    db_employee.first_name = employee.first_name
    db_employee.last_name = employee.last_name
    db_employee.email = employee.email
    db_employee.department = employee.department
    db_employee.designation = employee.designation
    db_employee.annual_salary = employee.annual_salary
    db_employee.tax_id = employee.tax_id

    db.commit()
    db.refresh(db_employee)

    return db_employee


def delete_employee(
    db: Session,
    employee_id: int
):

    db_employee = (
        db.query(Employee)
        .filter(Employee.id == employee_id)
        .first()
    )

    if not db_employee:
        return None

    db.delete(db_employee)
    db.commit()

    return True
