from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.employee import Employee


def get_dashboard_summary(db: Session):

    total_employees = db.query(Employee).count()

    active_employees = (
        db.query(Employee)
        .filter(Employee.is_active == True)
        .count()
    )

    total_departments = (
        db.query(Employee.department)
        .filter(Employee.is_active == True)
        .distinct()
        .count()
    )

    total_payroll = (
        db.query(
            func.coalesce(
                func.sum(Employee.annual_salary),
                0
            )
        )
        .filter(Employee.is_active == True)
        .scalar()
    )

    return {
        "total_employees": total_employees,
        "active_employees": active_employees,
        "departments": total_departments,
        "payroll": total_payroll,
    }
