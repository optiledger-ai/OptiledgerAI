from fastapi import (
    APIRouter,
    Depends,
    Request,
    Query,
)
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

import csv
import io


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
# HELPER
# ============================================================

def get_payroll_runs(db: Session):

    return (
        db.query(PayrollRun)
        .order_by(
            PayrollRun.period_year.desc(),
            PayrollRun.period_month.desc()
        )
        .all()
    )


# ============================================================
# PAYE REPORT
# ============================================================

@router.get(
    "/reports/paye",
    response_class=HTMLResponse
)
def paye_report(
    request: Request,
    payroll_run_id: str = Query(
        default="latest"
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    # ========================================================
    # RETRIEVE ALL PAYROLL RUNS
    # ========================================================

    payroll_runs = get_payroll_runs(db)

    # ========================================================
    # NO PAYROLL
    # ========================================================

    if not payroll_runs:

        return templates.TemplateResponse(
            request=request,
            name="paye_report.html",
            context={
                "request": request,
                "active_page": "reports",
                "current_user": current_user,

                "latest_payroll": None,
                "selected_payroll": None,

                "payroll_runs": [],
                "payroll_items": [],
                "employee_rows": [],

                "monthly_paye": [],

                "total_paye": 0,
                "total_gross": 0,
                "total_deductions": 0,
                "total_net": 0,
                "total_taxable_income": 0,

                "employee_count": 0,

                "selected_run_id": "latest",
                "selected_label": "No Payroll",
                "is_all_runs": False,
            }
        )

    # ========================================================
    # LATEST PAYROLL
    # ========================================================

    latest_payroll = payroll_runs[0]

    # ========================================================
    # DETERMINE SELECTED PAYROLL
    # ========================================================

    selected_payroll = None
    is_all_runs = False

    if payroll_run_id == "all":

        is_all_runs = True

    elif payroll_run_id in (
        "",
        "latest",
        None,
    ):

        selected_payroll = latest_payroll

    else:

        try:

            selected_id = int(
                payroll_run_id
            )

            selected_payroll = (
                db.query(PayrollRun)
                .filter(
                    PayrollRun.id == selected_id
                )
                .first()
            )

            if selected_payroll is None:
                selected_payroll = latest_payroll
                payroll_run_id = str(
                    latest_payroll.id
                )

        except (
            ValueError,
            TypeError
        ):

            selected_payroll = latest_payroll

            payroll_run_id = str(
                latest_payroll.id
            )

    # ========================================================
    # PAYROLL ITEMS
    #
    # If a particular payroll is selected, show that payroll.
    #
    # If "all" is selected, show every employee payroll item
    # across all payroll runs.
    # ========================================================

    employee_rows = []

    if is_all_runs:

        payroll_items = (
            db.query(
                PayrollItem,
                Employee,
                PayrollRun
            )
            .join(
                Employee,
                PayrollItem.employee_id == Employee.id
            )
            .join(
                PayrollRun,
                PayrollItem.payroll_run_id == PayrollRun.id
            )
            .order_by(
                PayrollRun.period_year.desc(),
                PayrollRun.period_month.desc(),
                Employee.last_name.asc(),
                Employee.first_name.asc()
            )
            .all()
        )

        for item, employee, payroll in payroll_items:

            employee_rows.append(
                {
                    "item": item,
                    "employee": employee,
                    "payroll": payroll,
                }
            )

    else:

        payroll_items = (
            db.query(
                PayrollItem,
                Employee
            )
            .join(
                Employee,
                PayrollItem.employee_id == Employee.id
            )
            .filter(
                PayrollItem.payroll_run_id
                == selected_payroll.id
            )
            .order_by(
                Employee.last_name.asc(),
                Employee.first_name.asc()
            )
            .all()
        )

        for item, employee in payroll_items:

            employee_rows.append(
                {
                    "item": item,
                    "employee": employee,
                    "payroll": selected_payroll,
                }
            )

    # ========================================================
    # SUMMARY FIGURES
    # ========================================================

    if is_all_runs:

        total_paye = sum(
            float(run.total_paye or 0)
            for run in payroll_runs
        )

        total_gross = sum(
            float(run.total_gross or 0)
            for run in payroll_runs
        )

        total_deductions = sum(
            float(run.total_deductions or 0)
            for run in payroll_runs
        )

        total_net = sum(
            float(run.total_net or 0)
            for run in payroll_runs
        )

        total_taxable_income = sum(
            float(item.taxable_income or 0)
            for item, employee, payroll in payroll_items
        )

        employee_count = sum(
            int(run.employee_count or 0)
            for run in payroll_runs
        )

        selected_label = "All Payroll Runs"

    else:

        total_paye = float(
            selected_payroll.total_paye or 0
        )

        total_gross = float(
            selected_payroll.total_gross or 0
        )

        total_deductions = float(
            selected_payroll.total_deductions or 0
        )

        total_net = float(
            selected_payroll.total_net or 0
        )

        total_taxable_income = sum(
            float(item.taxable_income or 0)
            for item, employee in payroll_items
        )

        employee_count = (
            selected_payroll.employee_count or 0
        )

        selected_label = (
            f"{selected_payroll.period_month:02d}/"
            f"{selected_payroll.period_year}"
        )

    # ========================================================
    # MONTHLY PAYE ANALYSIS
    #
    # Always retain the historical trend.
    # ========================================================

    monthly_paye = []

    for payroll in payroll_runs:

        gross = float(
            payroll.total_gross or 0
        )

        paye = float(
            payroll.total_paye or 0
        )

        if gross > 0:

            percentage = (
                paye / gross
            ) * 100

        else:

            percentage = 0

        period = (
            f"{payroll.period_month:02d}/"
            f"{payroll.period_year}"
        )

        monthly_paye.append(
            {
                "period": period,

                "employee_count":
                    payroll.employee_count or 0,

                "gross": gross,

                "paye": paye,

                "percentage": percentage,

                "status":
                    payroll.status or "draft",

                "payroll_run_id":
                    payroll.id,
            }
        )

    # ========================================================
    # SELECTED RUN STATUS
    # ========================================================

    if is_all_runs:

        selected_status = "Multiple Payroll Runs"

    else:

        selected_status = (
            selected_payroll.status
            or "draft"
        )

    # ========================================================
    # PAGE
    # ========================================================

    return templates.TemplateResponse(
        request=request,
        name="paye_report.html",
        context={

            "request": request,

            "active_page": "reports",

            "current_user":
                current_user,

            # Payroll runs
            "payroll_runs":
                payroll_runs,

            "latest_payroll":
                latest_payroll,

            "selected_payroll":
                selected_payroll,

            # PAYE rows
            "payroll_items":
                payroll_items,

            "employee_rows":
                employee_rows,

            # Monthly analysis
            "monthly_paye":
                monthly_paye,

            # Summary
            "total_paye":
                total_paye,

            "total_gross":
                total_gross,

            "total_deductions":
                total_deductions,

            "total_net":
                total_net,

            "total_taxable_income":
                total_taxable_income,

            "employee_count":
                employee_count,

            # Selection
            "selected_run_id":
                payroll_run_id,

            "selected_label":
                selected_label,

            "selected_status":
                selected_status,

            "is_all_runs":
                is_all_runs,
        }
    )


# ============================================================
# EXPORT PAYE SCHEDULE TO CSV
# ============================================================

@router.get(
    "/reports/paye/export"
)
def export_paye_schedule(
    payroll_run_id: str = Query(
        default="latest"
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    # ========================================================
    # GET PAYROLL RUNS
    # ========================================================

    payroll_runs = get_payroll_runs(db)

    if not payroll_runs:

        output = io.StringIO()

        writer = csv.writer(
            output
        )

        writer.writerow(
            [
                "PAYE Schedule"
            ]
        )

        writer.writerow(
            [
                "No payroll data available"
            ]
        )

        output.seek(0)

        return StreamingResponse(
            iter(
                [output.getvalue()]
            ),
            media_type="text/csv",
            headers={
                "Content-Disposition":
                    'attachment; filename="paye_schedule.csv"'
            }
        )

    # ========================================================
    # DETERMINE RUN
    # ========================================================

    if payroll_run_id == "all":

        selected_runs = payroll_runs

    elif payroll_run_id in (
        "",
        "latest",
        None,
    ):

        selected_runs = [
            payroll_runs[0]
        ]

    else:

        try:

            selected_id = int(
                payroll_run_id
            )

            selected_run = (
                db.query(PayrollRun)
                .filter(
                    PayrollRun.id
                    == selected_id
                )
                .first()
            )

            if selected_run:

                selected_runs = [
                    selected_run
                ]

            else:

                selected_runs = [
                    payroll_runs[0]
                ]

        except (
            ValueError,
            TypeError
        ):

            selected_runs = [
                payroll_runs[0]
            ]

    # ========================================================
    # GET ITEMS
    # ========================================================

    rows = (
        db.query(
            PayrollItem,
            Employee,
            PayrollRun
        )
        .join(
            Employee,
            PayrollItem.employee_id
            == Employee.id
        )
        .join(
            PayrollRun,
            PayrollItem.payroll_run_id
            == PayrollRun.id
        )
        .filter(
            PayrollItem.payroll_run_id.in_(
                [
                    run.id
                    for run in selected_runs
                ]
            )
        )
        .order_by(
            PayrollRun.period_year.desc(),
            PayrollRun.period_month.desc(),
            Employee.last_name.asc(),
            Employee.first_name.asc()
        )
        .all()
    )

    # ========================================================
    # BUILD CSV
    # ========================================================

    output = io.StringIO()

    writer = csv.writer(
        output
    )

    # --------------------------------------------------------
    # TITLE
    # --------------------------------------------------------

    if payroll_run_id == "all":

        title = "PAYE SCHEDULE - ALL PAYROLL RUNS"

    else:

        selected = selected_runs[0]

        title = (
            "PAYE SCHEDULE - "
            f"{selected.period_month:02d}/"
            f"{selected.period_year}"
        )

    writer.writerow(
        [title]
    )

    writer.writerow(
        []
    )

    # --------------------------------------------------------
    # HEADINGS
    # --------------------------------------------------------

    writer.writerow(
        [
            "Payroll Period",
            "Staff No.",
            "Employee Name",
            "Gross Salary",
            "Taxable Income",
            "Employee Pension",
            "PAYE",
            "Total Deductions",
            "Net Salary",
        ]
    )

    # --------------------------------------------------------
    # DATA
    # --------------------------------------------------------

    total_gross = 0
    total_taxable = 0
    total_pension = 0
    total_paye = 0
    total_deductions = 0
    total_net = 0

    for item, employee, payroll in rows:

        gross = float(
            item.gross_salary or 0
        )

        taxable = float(
            item.taxable_income or 0
        )

        pension = float(
            item.employee_pension or 0
        )

        paye = float(
            item.paye or 0
        )

        deductions = float(
            item.total_deductions or 0
        )

        net = float(
            item.net_salary or 0
        )

        total_gross += gross
        total_taxable += taxable
        total_pension += pension
        total_paye += paye
        total_deductions += deductions
        total_net += net

        period = (
            f"{payroll.period_month:02d}/"
            f"{payroll.period_year}"
        )

        employee_name = (
            f"{employee.first_name or ''} "
            f"{employee.last_name or ''}"
        ).strip()

        writer.writerow(
            [
                period,

                employee.staff_no
                if employee.staff_no
                else "",

                employee_name,

                f"{gross:.2f}",

                f"{taxable:.2f}",

                f"{pension:.2f}",

                f"{paye:.2f}",

                f"{deductions:.2f}",

                f"{net:.2f}",
            ]
        )

    # ========================================================
    # TOTALS
    # ========================================================

    writer.writerow([])

    writer.writerow(
        [
            "",
            "",
            "TOTAL",

            f"{total_gross:.2f}",

            f"{total_taxable:.2f}",

            f"{total_pension:.2f}",

            f"{total_paye:.2f}",

            f"{total_deductions:.2f}",

            f"{total_net:.2f}",
        ]
    )

    output.seek(0)

    # ========================================================
    # FILE NAME
    # ========================================================

    if payroll_run_id == "all":

        filename = (
            "paye_schedule_all_payroll_runs.csv"
        )

    else:

        selected = selected_runs[0]

        filename = (
            "paye_schedule_"
            f"{selected.period_year}_"
            f"{selected.period_month:02d}.csv"
        )

    # ========================================================
    # RETURN FILE
    # ========================================================

    return StreamingResponse(
        iter(
            [output.getvalue()]
        ),
        media_type="text/csv",
        headers={
            "Content-Disposition":
                f'attachment; filename="{filename}"'
        }
    )
