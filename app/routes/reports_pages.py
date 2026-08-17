from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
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
# REPORTS PAGE
# ============================================================

@router.get(
    "/reports",
    response_class=HTMLResponse
)
def reports_page(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    # ========================================================
    # RETRIEVE ALL PAYROLL RUNS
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
    # SUMMARY FIGURES
    # ========================================================

    total_payroll_runs = len(payroll_runs)

    processed_runs = sum(
        1
        for run in payroll_runs
        if (run.status or "").lower() == "processed"
    )

    total_gross = sum(
        float(run.total_gross or 0)
        for run in payroll_runs
    )

    total_paye = sum(
        float(run.total_paye or 0)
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

    # ========================================================
    # LATEST PAYROLL
    # ========================================================

    latest_payroll = (
        payroll_runs[0]
        if payroll_runs
        else None
    )

    # ========================================================
    # MONTHLY PAYROLL REPORT DATA
    # ========================================================

    monthly_payroll = []

    for run in reversed(payroll_runs):

        monthly_payroll.append(
            {
                "period": (
                    f"{run.period_month:02d}/"
                    f"{run.period_year}"
                ),

                "year": run.period_year,

                "month": run.period_month,

                "employee_count": (
                    run.employee_count or 0
                ),

                "gross": float(
                    run.total_gross or 0
                ),

                "paye": float(
                    run.total_paye or 0
                ),

                "deductions": float(
                    run.total_deductions or 0
                ),

                "net": float(
                    run.total_net or 0
                ),

                "status": (
                    run.status or "draft"
                ),

                "payroll_run_id": run.id,
            }
        )

    # ========================================================
    # DEPARTMENT PAYROLL ANALYSIS
    #
    # Default = latest payroll.
    #
    # User can select:
    #   - Latest payroll
    #   - Any specific payroll
    #   - All payroll runs
    # ========================================================

    department_run_param = (
        request.query_params.get(
            "department_run"
        )
    )

    selected_department_run = None
    department_scope_label = "Latest Payroll"

    # --------------------------------------------------------
    # Determine selected payroll
    # --------------------------------------------------------

    if department_run_param == "all":

        department_scope_label = (
            "All Payroll Runs"
        )

    elif department_run_param:

        try:

            selected_run_id = int(
                department_run_param
            )

            selected_department_run = (
                db.query(PayrollRun)
                .filter(
                    PayrollRun.id == selected_run_id
                )
                .first()
            )

            if selected_department_run:

                department_scope_label = (
                    f"{selected_department_run.period_month:02d}/"
                    f"{selected_department_run.period_year}"
                )

            else:

                selected_department_run = (
                    latest_payroll
                )

                department_scope_label = (
                    f"{latest_payroll.period_month:02d}/"
                    f"{latest_payroll.period_year}"
                    if latest_payroll
                    else "Latest Payroll"
                )

        except (TypeError, ValueError):

            selected_department_run = (
                latest_payroll
            )

    else:

        selected_department_run = (
            latest_payroll
        )

    # --------------------------------------------------------
    # Query payroll items + employee department
    # --------------------------------------------------------

    department_query = (
        db.query(
            PayrollItem,
            Employee
        )
        .join(
            Employee,
            Employee.id == PayrollItem.employee_id
        )
    )

    # --------------------------------------------------------
    # Apply payroll-run selection
    # --------------------------------------------------------

    if department_run_param == "all":

        # Keep all payroll runs.

        pass

    else:

        if selected_department_run:

            department_query = (
                department_query.filter(
                    PayrollItem.payroll_run_id
                    == selected_department_run.id
                )
            )

        else:

            # No payroll available.
            department_query = (
                department_query.filter(
                    PayrollItem.id == -1
                )
            )

    department_rows = (
        department_query
        .all()
    )

    # ========================================================
    # BUILD DEPARTMENT SUMMARY
    # ========================================================

    department_map = {}

    for payroll_item, employee in department_rows:

        department_name = (
            employee.department
            or "Unassigned"
        )

        if department_name not in department_map:

            department_map[
                department_name
            ] = {
                "department": department_name,
                "employee_ids": set(),
                "gross": 0.0,
                "paye": 0.0,
                "deductions": 0.0,
                "net": 0.0,
            }

        department_data = (
            department_map[
                department_name
            ]
        )

        # ----------------------------------------------------
        # Employee count
        # ----------------------------------------------------

        department_data[
            "employee_ids"
        ].add(
            employee.id
        )

        # ----------------------------------------------------
        # Financial totals
        # ----------------------------------------------------

        department_data[
            "gross"
        ] += float(
            payroll_item.gross_salary or 0
        )

        department_data[
            "paye"
        ] += float(
            payroll_item.paye or 0
        )

        department_data[
            "deductions"
        ] += float(
            payroll_item.total_deductions or 0
        )

        department_data[
            "net"
        ] += float(
            payroll_item.net_salary or 0
        )

    # ========================================================
    # CONVERT DEPARTMENT DATA TO TEMPLATE LIST
    # ========================================================

    department_payroll = []

    department_total_gross = sum(
        item["gross"]
        for item in department_map.values()
    )

    department_total_paye = sum(
        item["paye"]
        for item in department_map.values()
    )

    department_total_deductions = sum(
        item["deductions"]
        for item in department_map.values()
    )

    department_total_net = sum(
        item["net"]
        for item in department_map.values()
    )

    department_total_employees = sum(
        len(item["employee_ids"])
        for item in department_map.values()
    )

    # --------------------------------------------------------
    # Build final department rows
    # --------------------------------------------------------

    for item in department_map.values():

        gross = item["gross"]

        if department_total_gross > 0:

            gross_share = (
                gross
                / department_total_gross
            ) * 100

        else:

            gross_share = 0

        department_payroll.append(
            {
                "department": (
                    item["department"]
                ),

                "employee_count": len(
                    item["employee_ids"]
                ),

                "gross": gross,

                "paye": item["paye"],

                "deductions": (
                    item["deductions"]
                ),

                "net": item["net"],

                "gross_share": gross_share,
            }
        )

    # --------------------------------------------------------
    # Sort departments by gross payroll
    # --------------------------------------------------------

    department_payroll.sort(
        key=lambda item: item["gross"],
        reverse=True
    )

    # ========================================================
    # RENDER REPORTS PAGE
    # ========================================================

    return templates.TemplateResponse(
        request=request,
        name="reports.html",
        context={

            "request": request,

            "active_page": "reports",

            "current_user": current_user,

            # ------------------------------------------------
            # Existing report data
            # ------------------------------------------------

            "payroll_runs": payroll_runs,

            "total_payroll_runs":
                total_payroll_runs,

            "processed_runs":
                processed_runs,

            "total_gross":
                total_gross,

            "total_paye":
                total_paye,

            "total_deductions":
                total_deductions,

            "total_net":
                total_net,

            "latest_payroll":
                latest_payroll,

            # ------------------------------------------------
            # Monthly analytics
            # ------------------------------------------------

            "monthly_payroll":
                monthly_payroll,

            # ------------------------------------------------
            # Department analytics
            # ------------------------------------------------

            "department_payroll":
                department_payroll,

            "department_scope_label":
                department_scope_label,

            "selected_department_run":
                selected_department_run,

            "department_total_employees":
                department_total_employees,

            "department_total_gross":
                department_total_gross,

            "department_total_paye":
                department_total_paye,

            "department_total_deductions":
                department_total_deductions,

            "department_total_net":
                department_total_net,
        }
    )