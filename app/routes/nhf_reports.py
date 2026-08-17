from io import StringIO
import csv

from fastapi import APIRouter, Depends, Request
from fastapi.responses import (
    HTMLResponse,
    StreamingResponse,
)
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.core.dependencies import get_current_user

from app.models.user import User
from app.models.employee import Employee
from app.models.payroll import PayrollRun, PayrollItem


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
# NHF REPORT
# ============================================================

@router.get(
    "/reports/nhf",
    response_class=HTMLResponse
)
def nhf_report(
    request: Request,
    payroll_run_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    # --------------------------------------------------------
    # Retrieve payroll runs
    # --------------------------------------------------------

    payroll_runs = (
        db.query(PayrollRun)
        .order_by(
            PayrollRun.period_year.desc(),
            PayrollRun.period_month.desc()
        )
        .all()
    )

    # --------------------------------------------------------
    # No payroll runs
    # --------------------------------------------------------

    if not payroll_runs:

        return templates.TemplateResponse(
            request=request,
            name="nhf_report.html",
            context={
                "request": request,
                "active_page": "reports",
                "current_user": current_user,

                "payroll_runs": [],
                "selected_payroll": None,
                "employee_rows": [],

                "total_nhf": 0,
                "total_basic_salary": 0,
                "employee_count": 0,
            }
        )

    # --------------------------------------------------------
    # Determine selected payroll
    # --------------------------------------------------------

    selected_payroll = None

    if payroll_run_id is not None:

        selected_payroll = (
            db.query(PayrollRun)
            .filter(
                PayrollRun.id == payroll_run_id
            )
            .first()
        )

    # --------------------------------------------------------
    # Fall back to latest payroll
    # --------------------------------------------------------

    if selected_payroll is None:

        selected_payroll = payroll_runs[0]

    # --------------------------------------------------------
    # Retrieve payroll items with employee information
    # --------------------------------------------------------

    payroll_items = (
        db.query(
            PayrollItem,
            Employee
        )
        .join(
            Employee,
            Employee.id == PayrollItem.employee_id
        )
        .filter(
            PayrollItem.payroll_run_id
            == selected_payroll.id
        )
        .order_by(
            Employee.staff_no.asc()
        )
        .all()
    )

    # --------------------------------------------------------
    # Build clean employee rows
    # --------------------------------------------------------

    employee_rows = []

    total_basic_salary = 0.0
    total_nhf = 0.0

    for item, employee in payroll_items:

        basic_salary = float(
            item.basic_salary or 0
        )

        gross_salary = float(
            item.gross_salary or 0
        )

        nhf = float(
            item.nhf or 0
        )

        total_basic_salary += basic_salary
        total_nhf += nhf

        employee_rows.append(
            {
                "staff_no": employee.staff_no or "",

                "employee_name": (
                    f"{employee.first_name or ''} "
                    f"{employee.last_name or ''}"
                ).strip(),

                "department": (
                    employee.department or ""
                ),

                "designation": (
                    employee.designation or ""
                ),

                "basic_salary": basic_salary,

                "gross_salary": gross_salary,

                "nhf": nhf,

                "employee_id": employee.id,

                "payroll_item_id": item.id,
            }
        )

    # --------------------------------------------------------
    # Employee count
    # --------------------------------------------------------

    employee_count = len(
        employee_rows
    )

    # --------------------------------------------------------
    # Render page
    # --------------------------------------------------------

    return templates.TemplateResponse(
        request=request,
        name="nhf_report.html",
        context={
            "request": request,
            "active_page": "reports",
            "current_user": current_user,

            "payroll_runs": payroll_runs,

            "selected_payroll": selected_payroll,

            "employee_rows": employee_rows,

            "total_nhf": total_nhf,

            "total_basic_salary": total_basic_salary,

            "employee_count": employee_count,
        }
    )


# ============================================================
# NHF CSV EXPORT
# ============================================================

@router.get(
    "/reports/nhf/export"
)
def export_nhf_csv(
    payroll_run_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    # --------------------------------------------------------
    # Retrieve payroll runs
    # --------------------------------------------------------

    payroll_runs = (
        db.query(PayrollRun)
        .order_by(
            PayrollRun.period_year.desc(),
            PayrollRun.period_month.desc()
        )
        .all()
    )

    if not payroll_runs:

        return HTMLResponse(
            content=(
                "<h1>No Payroll Available</h1>"
                "<p>There is no payroll available "
                "for NHF export.</p>"
            ),
            status_code=404
        )

    # --------------------------------------------------------
    # Determine payroll
    # --------------------------------------------------------

    selected_payroll = None

    if payroll_run_id is not None:

        selected_payroll = (
            db.query(PayrollRun)
            .filter(
                PayrollRun.id == payroll_run_id
            )
            .first()
        )

    if selected_payroll is None:

        selected_payroll = payroll_runs[0]

    # --------------------------------------------------------
    # Retrieve payroll items and employees
    # --------------------------------------------------------

    payroll_items = (
        db.query(
            PayrollItem,
            Employee
        )
        .join(
            Employee,
            Employee.id == PayrollItem.employee_id
        )
        .filter(
            PayrollItem.payroll_run_id
            == selected_payroll.id
        )
        .order_by(
            Employee.staff_no.asc()
        )
        .all()
    )

    # --------------------------------------------------------
    # Build CSV in memory
    # --------------------------------------------------------

    output = StringIO()

    writer = csv.writer(
        output
    )

    # --------------------------------------------------------
    # Report heading
    # --------------------------------------------------------

    writer.writerow(
        [
            "OPTILEDGER AI"
        ]
    )

    writer.writerow(
        [
            "NHF CONTRIBUTION SCHEDULE"
        ]
    )

    writer.writerow(
        [
            "Payroll Period",
            (
                f"{selected_payroll.period_month:02d}/"
                f"{selected_payroll.period_year}"
            )
        ]
    )

    writer.writerow([])

    # --------------------------------------------------------
    # Headers
    # --------------------------------------------------------

    writer.writerow(
        [
            "S/N",
            "Staff No.",
            "Employee Name",
            "Department",
            "Basic Salary",
            "NHF Contribution",
        ]
    )

    # --------------------------------------------------------
    # Data rows
    # --------------------------------------------------------

    total_basic_salary = 0.0
    total_nhf = 0.0

    for index, (item, employee) in enumerate(
        payroll_items,
        start=1
    ):

        basic_salary = float(
            item.basic_salary or 0
        )

        nhf = float(
            item.nhf or 0
        )

        employee_name = (
            f"{employee.first_name or ''} "
            f"{employee.last_name or ''}"
        ).strip()

        total_basic_salary += basic_salary
        total_nhf += nhf

        writer.writerow(
            [
                index,
                employee.staff_no or "",
                employee_name,
                employee.department or "",
                f"{basic_salary:.2f}",
                f"{nhf:.2f}",
            ]
        )

    # --------------------------------------------------------
    # Total row
    # --------------------------------------------------------

    writer.writerow([])

    writer.writerow(
        [
            "",
            "",
            "",
            "TOTAL",
            f"{total_basic_salary:.2f}",
            f"{total_nhf:.2f}",
        ]
    )

    # --------------------------------------------------------
    # Prepare response
    # --------------------------------------------------------

    output.seek(0)

    filename = (
        f"NHF_Schedule_"
        f"{selected_payroll.period_year}_"
        f"{selected_payroll.period_month:02d}.csv"
    )

    return StreamingResponse(
        iter(
            [
                output.getvalue()
            ]
        ),
        media_type="text/csv",
        headers={
            "Content-Disposition":
                f'attachment; filename="{filename}"'
        }
    )
