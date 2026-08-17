from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, Response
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
# HELPER
# ============================================================

def employee_name(employee):
    """
    Safely construct the employee's display name.
    """

    first_name = getattr(
        employee,
        "first_name",
        ""
    ) or ""

    last_name = getattr(
        employee,
        "last_name",
        ""
    ) or ""

    full_name = (
        f"{first_name} {last_name}"
    ).strip()

    return full_name or f"Employee #{employee.id}"


# ============================================================
# PENSION SCHEDULE
# ============================================================

@router.get(
    "/reports/pension",
    response_class=HTMLResponse
)
def pension_schedule(
    request: Request,
    payroll_run_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    # ========================================================
    # RETRIEVE PAYROLL RUNS
    # ========================================================

    payroll_runs = (
        db.query(PayrollRun)
        .order_by(
            PayrollRun.period_year.desc(),
            PayrollRun.period_month.desc()
        )
        .all()
    )

    # ========================================================
    # NO PAYROLL
    # ========================================================

    if not payroll_runs:

        return templates.TemplateResponse(
            request=request,
            name="pension_report.html",
            context={
                "request": request,
                "active_page": "reports",
                "current_user": current_user,

                "payroll_runs": [],

                "latest_payroll": None,
                "selected_payroll": None,

                "selected_run_id": None,

                "pension_rows": [],

                "employee_count": 0,

                "total_pensionable": 0,
                "total_employee_pension": 0,
                "total_employer_pension": 0,
                "total_pension": 0,

                "is_all_runs": False,
            }
        )

    # ========================================================
    # LATEST PAYROLL
    # ========================================================

    latest_payroll = payroll_runs[0]

    # ========================================================
    # DETERMINE SELECTION
    #
    # No selection = latest payroll.
    # payroll_run_id = specific payroll.
    # payroll_run_id = 0 = all payroll runs.
    # ========================================================

    is_all_runs = (
        payroll_run_id == 0
    )

    selected_payroll = None

    if not is_all_runs:

        if payroll_run_id is None:

            selected_payroll = latest_payroll

        else:

            selected_payroll = (
                db.query(PayrollRun)
                .filter(
                    PayrollRun.id == payroll_run_id
                )
                .first()
            )

            # ------------------------------------------------
            # If invalid ID is supplied, fall back to latest
            # ------------------------------------------------

            if selected_payroll is None:
                selected_payroll = latest_payroll

    # ========================================================
    # BUILD PENSION ROWS
    # ========================================================

    pension_rows = []

    # ========================================================
    # ALL PAYROLL RUNS
    # ========================================================

    if is_all_runs:

        for payroll in payroll_runs:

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
                    PayrollItem.payroll_run_id == payroll.id
                )
                .order_by(
                    Employee.last_name,
                    Employee.first_name
                )
                .all()
            )

            for item, employee in payroll_items:

                employee_pension = float(
                    item.employee_pension or 0
                )

                employer_pension = float(
                    item.employer_pension or 0
                )

                pensionable = float(
                    item.pensionable_emoluments or 0
                )

                total_pension = (
                    employee_pension
                    + employer_pension
                )

                pension_rows.append({

                    "payroll_run_id": payroll.id,

                    "period": (
                        f"{payroll.period_month:02d}/"
                        f"{payroll.period_year}"
                    ),

                    "status": (
                        payroll.status or "draft"
                    ),

                    "employee_id": employee.id,

                    "employee_name": employee_name(
                        employee
                    ),

                    "pensionable": pensionable,

                    "employee_pension": (
                        employee_pension
                    ),

                    "employer_pension": (
                        employer_pension
                    ),

                    "total_pension": total_pension,
                })

    # ========================================================
    # SELECTED PAYROLL RUN
    # ========================================================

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
                Employee.last_name,
                Employee.first_name
            )
            .all()
        )

        for item, employee in payroll_items:

            employee_pension = float(
                item.employee_pension or 0
            )

            employer_pension = float(
                item.employer_pension or 0
            )

            pensionable = float(
                item.pensionable_emoluments or 0
            )

            total_pension = (
                employee_pension
                + employer_pension
            )

            pension_rows.append({

                "payroll_run_id": (
                    selected_payroll.id
                ),

                "period": (
                    f"{selected_payroll.period_month:02d}/"
                    f"{selected_payroll.period_year}"
                ),

                "status": (
                    selected_payroll.status
                    or "draft"
                ),

                "employee_id": employee.id,

                "employee_name": employee_name(
                    employee
                ),

                "pensionable": pensionable,

                "employee_pension": (
                    employee_pension
                ),

                "employer_pension": (
                    employer_pension
                ),

                "total_pension": total_pension,
            })

    # ========================================================
    # SUMMARY
    # ========================================================

    employee_count = len(
        pension_rows
    )

    total_pensionable = sum(
        row["pensionable"]
        for row in pension_rows
    )

    total_employee_pension = sum(
        row["employee_pension"]
        for row in pension_rows
    )

    total_employer_pension = sum(
        row["employer_pension"]
        for row in pension_rows
    )

    total_pension = (
        total_employee_pension
        + total_employer_pension
    )

    # ========================================================
    # PAGE
    # ========================================================

    return templates.TemplateResponse(
        request=request,
        name="pension_report.html",
        context={
            "request": request,
            "active_page": "reports",
            "current_user": current_user,

            "payroll_runs": payroll_runs,

            "latest_payroll": latest_payroll,

            "selected_payroll": selected_payroll,

            "selected_run_id": (
                0
                if is_all_runs
                else (
                    selected_payroll.id
                    if selected_payroll
                    else None
                )
            ),

            "pension_rows": pension_rows,

            "employee_count": employee_count,

            "total_pensionable": (
                total_pensionable
            ),

            "total_employee_pension": (
                total_employee_pension
            ),

            "total_employer_pension": (
                total_employer_pension
            ),

            "total_pension": total_pension,

            "is_all_runs": is_all_runs,
        }
    )


# ============================================================
# PENSION CSV EXPORT
# ============================================================

@router.get(
    "/reports/pension/export"
)
def export_pension_csv(
    payroll_run_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    import csv
    from io import StringIO

    # ========================================================
    # RETRIEVE PAYROLL RUNS
    # ========================================================

    payroll_runs = (
        db.query(PayrollRun)
        .order_by(
            PayrollRun.period_year.desc(),
            PayrollRun.period_month.desc()
        )
        .all()
    )

    # ========================================================
    # CSV BUFFER
    # ========================================================

    output = StringIO()

    writer = csv.writer(
        output
    )

    # ========================================================
    # HEADER
    # ========================================================

    writer.writerow([
        "Payroll Period",
        "Payroll Run ID",
        "Employee ID",
        "Employee Name",
        "Pensionable Emoluments",
        "Employee Pension",
        "Employer Pension",
        "Total Pension",
    ])

    # ========================================================
    # DETERMINE PAYROLL RUNS
    # ========================================================

    if payroll_run_id == 0:

        selected_runs = payroll_runs

    elif payroll_run_id:

        selected = (
            db.query(PayrollRun)
            .filter(
                PayrollRun.id == payroll_run_id
            )
            .first()
        )

        selected_runs = (
            [selected]
            if selected
            else []
        )

    else:

        selected_runs = (
            [payroll_runs[0]]
            if payroll_runs
            else []
        )

    # ========================================================
    # DATA
    # ========================================================

    for payroll in selected_runs:

        payroll_items = (
            db.query(
                PayrollItem,
                Employee
            )
            .join(
                Employee,
                PayrollItem.employee_id
                == Employee.id
            )
            .filter(
                PayrollItem.payroll_run_id
                == payroll.id
            )
            .order_by(
                Employee.last_name,
                Employee.first_name
            )
            .all()
        )

        period = (
            f"{payroll.period_month:02d}/"
            f"{payroll.period_year}"
        )

        for item, employee in payroll_items:

            employee_pension = float(
                item.employee_pension or 0
            )

            employer_pension = float(
                item.employer_pension or 0
            )

            total_pension = (
                employee_pension
                + employer_pension
            )

            writer.writerow([

                period,

                payroll.id,

                employee.id,

                employee_name(
                    employee
                ),

                f"{float(
                    item.pensionable_emoluments or 0
                ):,.2f}",

                f"{employee_pension:,.2f}",

                f"{employer_pension:,.2f}",

                f"{total_pension:,.2f}",
            ])

    # ========================================================
    # RESPONSE
    # ========================================================

    filename = (
        "pension_schedule.csv"
        if payroll_run_id == 0
        else "pension_schedule_selected.csv"
    )

    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={
            "Content-Disposition": (
                f'attachment; filename="{filename}"'
            )
        }
    )
