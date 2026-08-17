from fastapi import APIRouter, Depends, Request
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
# TAX / EMPLOYEE RECONCILIATION
# ============================================================

@router.get("/reports/reconciliation")
def tax_employee_reconciliation(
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
    # No payroll available
    # --------------------------------------------------------

    if not payroll_runs:

        return templates.TemplateResponse(
            request=request,
            name="tax_reconciliation.html",
            context={
                "request": request,
                "active_page": "reports",
                "current_user": current_user,

                "payroll_runs": [],
                "selected_payroll": None,
                "employee_rows": [],

                "employee_count": 0,

                "employee_gross": 0,
                "payroll_gross": 0,
                "gross_difference": 0,

                "employee_taxable_income": 0,

                "employee_paye": 0,
                "payroll_paye": 0,
                "paye_difference": 0,

                "employee_pension": 0,
                "payroll_employee_pension": 0,
                "pension_difference": 0,

                "employee_employer_pension": 0,
                "payroll_employer_pension": 0,
                "employer_pension_difference": 0,

                "employee_nhf": 0,
                "payroll_nhf": 0,
                "nhf_difference": 0,

                "employee_nhis": 0,
                "payroll_nhis": 0,
                "nhis_difference": 0,

                "employee_deductions": 0,
                "payroll_deductions": 0,
                "deductions_difference": 0,

                "employee_net": 0,
                "payroll_net": 0,
                "net_difference": 0,

                "reconciliation_status": "No Payroll",
                "is_balanced": False,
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
    # Default to latest payroll
    # --------------------------------------------------------

    if selected_payroll is None:

        selected_payroll = payroll_runs[0]

    # --------------------------------------------------------
    # Retrieve payroll items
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
    # Employee-level totals
    # --------------------------------------------------------

    employee_gross = 0.0
    employee_taxable_income = 0.0
    employee_paye = 0.0

    employee_pension = 0.0
    employee_employer_pension = 0.0

    employee_nhf = 0.0
    employee_nhis = 0.0

    employee_deductions = 0.0
    employee_net = 0.0

    employee_rows = []

    # --------------------------------------------------------
    # Process employees
    # --------------------------------------------------------

    for item, employee in payroll_items:

        gross = float(
            item.gross_salary or 0
        )

        taxable_income = float(
            item.taxable_income or 0
        )

        paye = float(
            item.paye or 0
        )

        pension = float(
            item.employee_pension or 0
        )

        employer_pension = float(
            item.employer_pension or 0
        )

        nhf = float(
            item.nhf or 0
        )

        nhis = float(
            item.nhis or 0
        )

        deductions = float(
            item.total_deductions or 0
        )

        net = float(
            item.net_salary or 0
        )

        employee_gross += gross
        employee_taxable_income += taxable_income
        employee_paye += paye

        employee_pension += pension
        employee_employer_pension += employer_pension

        employee_nhf += nhf
        employee_nhis += nhis

        employee_deductions += deductions
        employee_net += net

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

                "gross": gross,

                "taxable_income": taxable_income,

                "paye": paye,

                "employee_pension": pension,

                "employer_pension": employer_pension,

                "nhf": nhf,

                "nhis": nhis,

                "total_deductions": deductions,

                "net_salary": net,
            }
        )

    # --------------------------------------------------------
    # Payroll control totals
    # --------------------------------------------------------

    payroll_gross = float(
        selected_payroll.total_gross or 0
    )

    payroll_paye = float(
        selected_payroll.total_paye or 0
    )

    payroll_employee_pension = float(
        selected_payroll.total_employee_pension or 0
    )

    payroll_employer_pension = float(
        selected_payroll.total_employer_pension or 0
    )

    payroll_nhf = float(
        selected_payroll.total_nhf or 0
    )

    payroll_nhis = float(
        selected_payroll.total_nhis or 0
    )

    payroll_deductions = float(
        selected_payroll.total_deductions or 0
    )

    payroll_net = float(
        selected_payroll.total_net or 0
    )

    # --------------------------------------------------------
    # Differences
    # --------------------------------------------------------

    gross_difference = (
        employee_gross - payroll_gross
    )

    paye_difference = (
        employee_paye - payroll_paye
    )

    pension_difference = (
        employee_pension
        - payroll_employee_pension
    )

    employer_pension_difference = (
        employee_employer_pension
        - payroll_employer_pension
    )

    nhf_difference = (
        employee_nhf - payroll_nhf
    )

    nhis_difference = (
        employee_nhis - payroll_nhis
    )

    deductions_difference = (
        employee_deductions
        - payroll_deductions
    )

    net_difference = (
        employee_net - payroll_net
    )

    # --------------------------------------------------------
    # Reconciliation tolerance
    #
    # Small differences caused by decimal rounding are accepted.
    # --------------------------------------------------------

    tolerance = 0.01

    differences = [
        gross_difference,
        paye_difference,
        pension_difference,
        employer_pension_difference,
        nhf_difference,
        nhis_difference,
        deductions_difference,
        net_difference,
    ]

    is_balanced = all(
        abs(value) <= tolerance
        for value in differences
    )

    reconciliation_status = (
        "Balanced"
        if is_balanced
        else "Variance Detected"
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
        name="tax_reconciliation.html",
        context={
            "request": request,
            "active_page": "reports",
            "current_user": current_user,

            "payroll_runs": payroll_runs,
            "selected_payroll": selected_payroll,

            "employee_rows": employee_rows,
            "employee_count": employee_count,

            # Employee totals
            "employee_gross": employee_gross,
            "employee_taxable_income":
                employee_taxable_income,
            "employee_paye": employee_paye,

            "employee_pension":
                employee_pension,

            "employee_employer_pension":
                employee_employer_pension,

            "employee_nhf": employee_nhf,
            "employee_nhis":
                employee_nhis,

            "employee_deductions":
                employee_deductions,

            "employee_net":
                employee_net,

            # Payroll totals
            "payroll_gross": payroll_gross,
            "payroll_paye": payroll_paye,

            "payroll_employee_pension":
                payroll_employee_pension,

            "payroll_employer_pension":
                payroll_employer_pension,

            "payroll_nhf": payroll_nhf,
            "payroll_nhis":
                payroll_nhis,

            "payroll_deductions":
                payroll_deductions,

            "payroll_net":
                payroll_net,

            # Differences
            "gross_difference":
                gross_difference,

            "paye_difference":
                paye_difference,

            "pension_difference":
                pension_difference,

            "employer_pension_difference":
                employer_pension_difference,

            "nhf_difference":
                nhf_difference,

            "nhis_difference":
                nhis_difference,

            "deductions_difference":
                deductions_difference,

            "net_difference":
                net_difference,

            # Status
            "reconciliation_status":
                reconciliation_status,

            "is_balanced":
                is_balanced,
        }
    )
