from fastapi import APIRouter, Depends, Request
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.core.dependencies import get_current_user

from app.models.user import User
from app.models.payroll import PayrollRun, PayrollItem
from app.models.employee import Employee


# ============================================================
# ROUTER
# ============================================================

router = APIRouter()


# ============================================================
# TEMPLATES
# ============================================================

templates = Jinja2Templates(
    directory="app/templates"
)


# ============================================================
# STATUTORY DEDUCTIONS REPORT
# ============================================================

@router.get("/reports/deductions")
def statutory_deductions_report(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    # --------------------------------------------------------
    # Latest payroll
    # --------------------------------------------------------

    latest_payroll = (
        db.query(PayrollRun)
        .order_by(
            PayrollRun.period_year.desc(),
            PayrollRun.period_month.desc()
        )
        .first()
    )

    # --------------------------------------------------------
    # No payroll available
    # --------------------------------------------------------

    if not latest_payroll:

        return templates.TemplateResponse(
            request=request,
            name="statutory_deductions.html",
            context={
                "request": request,
                "active_page": "reports",
                "current_user": current_user,

                "latest_payroll": None,
                "employee_rows": [],

                "total_paye": 0,
                "total_employee_pension": 0,
                "total_employer_pension": 0,
                "total_nhf": 0,
                "total_nhis": 0,
                "total_staff_debit": 0,
                "total_loan_repayment": 0,
                "total_other_deductions": 0,
                "total_deductions": 0,
            }
        )

    # --------------------------------------------------------
    # Employee payroll items
    # --------------------------------------------------------

    employee_rows = (
        db.query(
            PayrollItem,
            Employee
        )
        .join(
            Employee,
            PayrollItem.employee_id == Employee.id
        )
        .filter(
            PayrollItem.payroll_run_id == latest_payroll.id
        )
        .order_by(
            Employee.last_name,
            Employee.first_name
        )
        .all()
    )

    # --------------------------------------------------------
    # Summary figures
    # --------------------------------------------------------

    total_paye = float(
        latest_payroll.total_paye or 0
    )

    total_employee_pension = float(
        latest_payroll.total_employee_pension or 0
    )

    total_employer_pension = float(
        latest_payroll.total_employer_pension or 0
    )

    total_nhf = float(
        latest_payroll.total_nhf or 0
    )

    total_nhis = float(
        latest_payroll.total_nhis or 0
    )

    total_staff_debit = float(
        latest_payroll.total_staff_debit or 0
    )

    total_loan_repayment = float(
        latest_payroll.total_loan_repayment or 0
    )

    total_other_deductions = float(
        latest_payroll.total_other_deductions or 0
    )

    total_deductions = float(
        latest_payroll.total_deductions or 0
    )

    # --------------------------------------------------------
    # Page
    # --------------------------------------------------------

    return templates.TemplateResponse(
        request=request,
        name="statutory_deductions.html",
        context={
            "request": request,
            "active_page": "reports",
            "current_user": current_user,

            "latest_payroll": latest_payroll,
            "employee_rows": employee_rows,

            "total_paye": total_paye,
            "total_employee_pension": total_employee_pension,
            "total_employer_pension": total_employer_pension,
            "total_nhf": total_nhf,
            "total_nhis": total_nhis,
            "total_staff_debit": total_staff_debit,
            "total_loan_repayment": total_loan_repayment,
            "total_other_deductions": total_other_deductions,
            "total_deductions": total_deductions,
        }
    )
