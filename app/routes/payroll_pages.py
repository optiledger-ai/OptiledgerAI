from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import (
    HTMLResponse,
    RedirectResponse,
    StreamingResponse
)
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from io import BytesIO
import csv

from app.database.connection import get_db
from app.models.payroll import PayrollRun, PayrollItem
from app.models.employee import Employee

from app.services.payroll_service import (
    create_payroll_run,
    validate_payroll_run,
    approve_payroll,
    process_payroll,
)
from app.core.dependencies import get_current_user
from app.models.user import User
from datetime import datetime, timezone

# =====================================================
# ROUTER
# =====================================================

router = APIRouter()

templates = Jinja2Templates(
    directory="app/templates"
)


# =====================================================
# PAYROLL MANAGEMENT PAGE
# =====================================================

@router.get(
    "/payroll",
    response_class=HTMLResponse
)
def payroll_page(
    request: Request,
    db: Session = Depends(get_db)
):

    payroll_runs = (
        db.query(PayrollRun)
        .order_by(
            PayrollRun.period_year.desc(),
            PayrollRun.period_month.desc()
        )
        .all()
    )

    return templates.TemplateResponse(
        request=request,
        name="payroll.html",
        context={
            "request": request,
            "active_page": "payroll",
            "runs": payroll_runs
        }
    )


# =====================================================
# CREATE PAYROLL PAGE
# =====================================================

@router.get(
    "/payroll/create",
    response_class=HTMLResponse
)
def create_payroll_page(
    request: Request
):

    current_year = 2026

    years = [
        current_year - 1,
        current_year,
        current_year + 1
    ]

    return templates.TemplateResponse(
        request=request,
        name="payroll_create.html",
        context={
            "request": request,
            "active_page": "payroll",
            "years": years
        }
    )


# =====================================================
# CREATE PAYROLL RUN
# =====================================================

@router.post(
    "/payroll/create"
)
def create_payroll_from_page(
    year: int = Form(...),
    month: int = Form(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    payroll_run = create_payroll_run(
        db,
        year,
        month
    )

    return RedirectResponse(
        url=f"/payroll/view/{payroll_run.id}",
        status_code=303
    )


# =====================================================
# VALIDATE PAYROLL
# =====================================================

@router.post(
    "/payroll/view/{payroll_run_id}/validate"
)
def validate_payroll_from_page(
    payroll_run_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    validation = validate_payroll_run(
        db,
        payroll_run_id
    )

    if not validation["valid"]:

        return RedirectResponse(
            url=(
                f"/payroll/view/"
                f"{payroll_run_id}"
                f"?validation=failed"
            ),
            status_code=303
        )

    # -------------------------------------------------
    # Record validation audit information
    # -------------------------------------------------

    payroll_run = (
        db.query(PayrollRun)
        .filter(
            PayrollRun.id == payroll_run_id
        )
        .first()
    )

    if payroll_run is None:

        return HTMLResponse(
            content=(
                "<h1>Payroll Not Found</h1>"
                "<p>The requested payroll run does not exist.</p>"
            ),
            status_code=404
        )

    payroll_run.validated_by = current_user.id
    payroll_run.validated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(payroll_run)

    return RedirectResponse(
        url=(
            f"/payroll/view/"
            f"{payroll_run_id}"
            f"?validation=success"
        ),
        status_code=303
    )


# =====================================================
# APPROVE PAYROLL
# =====================================================

@router.post(
    "/payroll/view/{payroll_run_id}/approve"
)
def approve_payroll_from_page(
    payroll_run_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    approve_payroll(
        db,
        payroll_run_id,
        current_user.id
    )

    return RedirectResponse(
        url=(
            f"/payroll/view/"
            f"{payroll_run_id}"
            f"?approval=success"
        ),
        status_code=303
    )


# =====================================================
# PROCESS PAYROLL
# =====================================================

@router.post(
    "/payroll/view/{payroll_run_id}/process"
)
def process_payroll_from_page(
    payroll_run_id: int,
    db: Session = Depends(get_db)
):

    process_payroll(
        db,
        payroll_run_id
    )

    return RedirectResponse(
        url=(
            f"/payroll/view/"
            f"{payroll_run_id}"
            f"?processing=success"
        ),
        status_code=303
    )


# =====================================================
# PAYROLL DETAILS PAGE
# =====================================================

@router.get(
    "/payroll/view/{payroll_run_id}",
    response_class=HTMLResponse
)
def payroll_details_page(
    payroll_run_id: int,
    request: Request,
    db: Session = Depends(get_db)
):

    # -------------------------------------------------
    # Find payroll run
    # -------------------------------------------------

    payroll_run = (
        db.query(PayrollRun)
        .filter(
            PayrollRun.id == payroll_run_id
        )
        .first()
    )

    # -------------------------------------------------
    # Payroll not found
    # -------------------------------------------------

    if payroll_run is None:

        return HTMLResponse(
            content=(
                "<h1>Payroll Not Found</h1>"
                "<p>The requested payroll run does not exist.</p>"
            ),
            status_code=404
        )

    # -------------------------------------------------
    # Get payroll items
    # -------------------------------------------------

    payroll_items = (
        db.query(PayrollItem)
        .filter(
            PayrollItem.payroll_run_id
            == payroll_run.id
        )
        .all()
    )

    # =================================================
    # QUERY STRING STATUS
    # =================================================

    validation_status = request.query_params.get(
        "validation"
    )

    approval_status = request.query_params.get(
        "approval"
    )

    processing_status = request.query_params.get(
        "processing"
    )

    # =================================================
    # DETERMINE WORKFLOW STATE
    # =================================================

    # -----------------------------------------------
    # PROCESSED
    # -----------------------------------------------

    is_locked = (
        payroll_run.status == "processed"
    )

    # -----------------------------------------------
    # CAN VALIDATE
    # -----------------------------------------------

    can_validate = (
        payroll_run.status == "draft"
        and validation_status != "success"
    )

    # -----------------------------------------------
    # CAN APPROVE
    # -----------------------------------------------

    can_approve = (
        payroll_run.status == "draft"
        and validation_status == "success"
    )

    # -----------------------------------------------
    # CAN PROCESS
    # -----------------------------------------------

    can_process = (
        payroll_run.status == "approved"
    )

    # =================================================
    # RETURN TEMPLATE
    # =================================================

    return templates.TemplateResponse(
        request=request,
        name="payroll_details.html",
        context={
            "request": request,
            "active_page": "payroll",

            # Payroll data
            "payroll_run": payroll_run,
            "payroll_items": payroll_items,

            # Query status
            "validation_status": validation_status,
            "approval_status": approval_status,
            "processing_status": processing_status,

            # Workflow controls
            "can_validate": can_validate,
            "can_approve": can_approve,
            "can_process": can_process,
            "is_locked": is_locked
        }
    )

# =====================================================
# EMPLOYEE PAYSLIP
# =====================================================

@router.get(
    "/payroll/view/{payroll_run_id}/payslip/{employee_id}",
    response_class=HTMLResponse
)
def employee_payslip_page(
    payroll_run_id: int,
    employee_id: int,
    request: Request,
    db: Session = Depends(get_db)
):

    # -------------------------------------------------
    # Find payroll run
    # -------------------------------------------------

    payroll_run = (
        db.query(PayrollRun)
        .filter(
            PayrollRun.id == payroll_run_id
        )
        .first()
    )

    if payroll_run is None:

        return HTMLResponse(
            content=(
                "<h1>Payroll Not Found</h1>"
                "<p>The requested payroll run does not exist.</p>"
            ),
            status_code=404
        )

    # -------------------------------------------------
    # Find payroll item
    # -------------------------------------------------

    payroll_item = (
        db.query(PayrollItem)
        .filter(
            PayrollItem.payroll_run_id == payroll_run_id,
            PayrollItem.employee_id == employee_id
        )
        .first()
    )

    if payroll_item is None:

        return HTMLResponse(
            content=(
                "<h1>Payslip Not Found</h1>"
                "<p>No payroll record was found for this employee.</p>"
            ),
            status_code=404
        )

    # -------------------------------------------------
    # Find employee
    # -------------------------------------------------

    from app.models.employee import Employee

    employee = (
        db.query(Employee)
        .filter(
            Employee.id == employee_id
        )
        .first()
    )

    if employee is None:

        return HTMLResponse(
            content=(
                "<h1>Employee Not Found</h1>"
                "<p>The employee record does not exist.</p>"
            ),
            status_code=404
        )

    # -------------------------------------------------
    # Return payslip
    # -------------------------------------------------

    return templates.TemplateResponse(
        request=request,
        name="payslip.html",
        context={
            "request": request,
            "active_page": "payroll",

            "payroll_run": payroll_run,
            "payroll_item": payroll_item,
            "employee": employee
        }
    )

# ============================================================
# PAYROLL REGISTER
# ============================================================

@router.get(
    "/payroll/view/{payroll_run_id}/register",
    response_class=HTMLResponse
)
def payroll_register_page(
    payroll_run_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Display the payroll register.

    The page allows the user to:
    - View the selected payroll run
    - Switch to another payroll run
    - View all payroll runs
    - See payroll summary figures
    - View employee-by-employee payroll details
    """

    # --------------------------------------------------------
    # Retrieve selected payroll run
    # --------------------------------------------------------

    selected_payroll = (
        db.query(PayrollRun)
        .filter(
            PayrollRun.id == payroll_run_id
        )
        .first()
    )

    # --------------------------------------------------------
    # Payroll run not found
    # --------------------------------------------------------

    if not selected_payroll:

        return templates.TemplateResponse(
            request=request,
            name="payroll_register.html",
            context={
                "request": request,
                "active_page": "payroll",
                "current_user": current_user,

                "selected_payroll": None,
                "payroll_run": None,

                "payroll_runs": [],
                "payroll_items": [],

                "total_employees": 0,
                "total_gross": 0,
                "total_paye": 0,
                "total_employee_pension": 0,
                "total_nhf": 0,
                "total_nhis": 0,
                "total_deductions": 0,
                "total_net": 0,

                "error_message": (
                    "The selected payroll run could not be found."
                )
            }
        )

    # --------------------------------------------------------
    # Retrieve all payroll runs
    #
    # Used by the selector at the top of the page.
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
    # Retrieve payroll items
    #
    # Join with Employee so the register can display
    # employee information.
    # --------------------------------------------------------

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
            PayrollItem.payroll_run_id == selected_payroll.id
        )
        .order_by(
            Employee.last_name,
            Employee.first_name
        )
        .all()
    )

    # --------------------------------------------------------
    # Summary figures
    #
    # Calculate these from the selected payroll run.
    # --------------------------------------------------------

    total_employees = (
        selected_payroll.employee_count or
        len(payroll_items)
    )

    total_gross = float(
        selected_payroll.total_gross or 0
    )

    total_paye = float(
        selected_payroll.total_paye or 0
    )

    total_employee_pension = float(
        selected_payroll.total_employee_pension or 0
    )

    total_nhf = float(
        selected_payroll.total_nhf or 0
    )

    total_nhis = float(
        selected_payroll.total_nhis or 0
    )

    total_deductions = float(
        selected_payroll.total_deductions or 0
    )

    total_net = float(
        selected_payroll.total_net or 0
    )

    # --------------------------------------------------------
    # Payroll status
    # --------------------------------------------------------

    payroll_status = (
        selected_payroll.status or "draft"
    ).lower()

    # --------------------------------------------------------
    # Return register page
    # --------------------------------------------------------

    return templates.TemplateResponse(
        request=request,
        name="payroll_register.html",
        context={

            "request": request,

            "active_page": "payroll",

            "current_user": current_user,

            # Selected payroll
            "selected_payroll": selected_payroll,
            "payroll_run": selected_payroll,

            # Payroll selector
            "payroll_runs": payroll_runs,

            # Register data
            "payroll_items": payroll_items,

            # Summary
            "total_employees": total_employees,
            "total_gross": total_gross,
            "total_paye": total_paye,
            "total_employee_pension": total_employee_pension,
            "total_nhf": total_nhf,
            "total_nhis": total_nhis,
            "total_deductions": total_deductions,
            "total_net": total_net,

            # Status
            "payroll_status": payroll_status,

            # Error
            "error_message": None
        }
    )

    # -------------------------------------------------
    # Find payroll run
    # -------------------------------------------------

    payroll_run = (
        db.query(PayrollRun)
        .filter(
            PayrollRun.id == payroll_run_id
        )
        .first()
    )

    # -------------------------------------------------
    # Payroll not found
    # -------------------------------------------------

    if payroll_run is None:

        return HTMLResponse(
            content=(
                "<h1>Payroll Not Found</h1>"
                "<p>The requested payroll run does not exist.</p>"
            ),
            status_code=404
        )

    # -------------------------------------------------
    # Get payroll items with employee information
    # -------------------------------------------------

    payroll_items = (
        db.query(PayrollItem, Employee)
        .join(
            Employee,
            Employee.id == PayrollItem.employee_id
        )
        .filter(
            PayrollItem.payroll_run_id == payroll_run_id
        )
        .order_by(
            Employee.staff_no.asc()
        )
        .all()
    )

    # -------------------------------------------------
    # Return payroll register
    # -------------------------------------------------

    return templates.TemplateResponse(
        request=request,
        name="payroll_register.html",
        context={
            "request": request,
            "active_page": "payroll",
            "payroll_run": payroll_run,
            "payroll_items": payroll_items
        }
    )

# =====================================================
# DOWNLOAD PAYROLL REGISTER AS EXCEL
# =====================================================

@router.get(
    "/payroll/view/{payroll_run_id}/register/excel"
)
def download_payroll_register_excel(
    payroll_run_id: int,
    db: Session = Depends(get_db)
):

    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter

    from app.models.employee import Employee

    # -------------------------------------------------
    # Find payroll run
    # -------------------------------------------------

    payroll_run = (
        db.query(PayrollRun)
        .filter(
            PayrollRun.id == payroll_run_id
        )
        .first()
    )

    if payroll_run is None:

        return HTMLResponse(
            content=(
                "<h1>Payroll Not Found</h1>"
                "<p>The requested payroll run does not exist.</p>"
            ),
            status_code=404
        )

    # -------------------------------------------------
    # Get payroll items
    # -------------------------------------------------

    payroll_items = (
        db.query(PayrollItem)
        .filter(
            PayrollItem.payroll_run_id == payroll_run_id
        )
        .all()
    )

    # -------------------------------------------------
    # Create workbook
    # -------------------------------------------------

    workbook = Workbook()

    worksheet = workbook.active
    worksheet.title = "Payroll Register"

    # -------------------------------------------------
    # Report title
    # -------------------------------------------------

    worksheet["A1"] = "OPTILEDGER AI"
    worksheet["A1"].font = Font(
        bold=True,
        size=16
    )

    worksheet["A2"] = "PAYROLL REGISTER"
    worksheet["A2"].font = Font(
        bold=True,
        size=14
    )

    worksheet["A3"] = (
        f"Payroll Period: "
        f"{payroll_run.period_month:02d}/"
        f"{payroll_run.period_year}"
    )

    worksheet["A4"] = (
        f"Payroll Run: #{payroll_run.id}"
    )

    worksheet["A5"] = (
        f"Status: {payroll_run.status.upper()}"
    )

    # -------------------------------------------------
    # Headers
    # -------------------------------------------------

    headers = [
        "Staff No.",
        "Employee Name",
        "Department",
        "Designation",

        "Basic Salary",
        "Housing Allowance",
        "Transport Allowance",
        "Meal Allowance",
        "Utility Allowance",
        "Responsibility Allowance",
        "Other Allowances",

        "Gross Salary",

        "Employee Pension",
        "Employer Pension",

        "NHF",
        "NHIS",

        "Staff Debit",
        "Loan Repayment",
        "Other Deductions",

        "PAYE",

        "Total Deductions",
        "Net Salary"
    ]

    header_row = 7

    for column, header in enumerate(
        headers,
        start=1
    ):

        cell = worksheet.cell(
            row=header_row,
            column=column
        )

        cell.value = header
        cell.font = Font(bold=True)
        cell.alignment = Alignment(
            horizontal="center",
            vertical="center"
        )

    # -------------------------------------------------
    # Payroll data
    # -------------------------------------------------

    row_number = header_row + 1

    for payroll_item in payroll_items:

        employee = (
            db.query(Employee)
            .filter(
                Employee.id ==
                payroll_item.employee_id
            )
            .first()
        )

        employee_name = "Unknown Employee"

        if employee:

            employee_name = (
                f"{employee.first_name} "
                f"{employee.last_name}"
            )

        values = [
            employee.staff_no if employee else "",
            employee_name,
            employee.department if employee else "",
            employee.designation if employee else "",

            float(payroll_item.basic_salary or 0),
            float(payroll_item.housing_allowance or 0),
            float(payroll_item.transport_allowance or 0),
            float(payroll_item.meal_allowance or 0),
            float(payroll_item.utility_allowance or 0),
            float(payroll_item.responsibility_allowance or 0),
            float(payroll_item.other_allowances or 0),

            float(payroll_item.gross_salary or 0),

            float(payroll_item.employee_pension or 0),
            float(payroll_item.employer_pension or 0),

            float(payroll_item.nhf or 0),
            float(payroll_item.nhis or 0),

            float(payroll_item.staff_debit or 0),
            float(payroll_item.loan_repayment or 0),
            float(payroll_item.other_deductions or 0),

            float(payroll_item.paye or 0),

            float(payroll_item.total_deductions or 0),
            float(payroll_item.net_salary or 0)
        ]

        for column, value in enumerate(
            values,
            start=1
        ):

            worksheet.cell(
                row=row_number,
                column=column,
                value=value
            )

        row_number += 1

    # -------------------------------------------------
    # Number formatting
    # -------------------------------------------------

    for row in worksheet.iter_rows(
        min_row=header_row + 1,
        max_row=row_number - 1
    ):

        for cell in row:

            if isinstance(
                cell.value,
                (int, float)
            ):

                cell.number_format = '#,##0.00'

    # -------------------------------------------------
    # Freeze header row
    # -------------------------------------------------

    worksheet.freeze_panes = "A8"

    # -------------------------------------------------
    # Auto width
    # -------------------------------------------------

    for column_cells in worksheet.columns:

        max_length = 0

        column_letter = get_column_letter(
            column_cells[0].column
        )

        for cell in column_cells:

            if cell.value is not None:

                max_length = max(
                    max_length,
                    len(str(cell.value))
                )

        worksheet.column_dimensions[
            column_letter
        ].width = min(
            max_length + 2,
            35
        )

    # -------------------------------------------------
    # Create Excel file in memory
    # -------------------------------------------------

    buffer = BytesIO()

    workbook.save(buffer)

    buffer.seek(0)

    # -------------------------------------------------
    # Filename
    # -------------------------------------------------

    filename = (
        f"Payroll_Register_"
        f"{payroll_run.period_year}_"
        f"{payroll_run.period_month:02d}.xlsx"
    )

    # -------------------------------------------------
    # Return Excel file
    # -------------------------------------------------

    return StreamingResponse(
        buffer,
        media_type=(
            "application/vnd.openxmlformats-"
            "officedocument.spreadsheetml.sheet"
        ),
        headers={
            "Content-Disposition":
                f'attachment; filename="{filename}"'
        }
    )

# =====================================================
# DOWNLOAD PAYROLL REGISTER AS CSV
# =====================================================

@router.get(
    "/payroll/view/{payroll_run_id}/register/csv"
)
def download_payroll_register_csv(
    payroll_run_id: int,
    db: Session = Depends(get_db)
):

    from app.models.employee import Employee

    # -------------------------------------------------
    # Find payroll run
    # -------------------------------------------------

    payroll_run = (
        db.query(PayrollRun)
        .filter(
            PayrollRun.id == payroll_run_id
        )
        .first()
    )

    if payroll_run is None:

        return HTMLResponse(
            content=(
                "<h1>Payroll Not Found</h1>"
                "<p>The requested payroll run does not exist.</p>"
            ),
            status_code=404
        )

    # -------------------------------------------------
    # Get payroll items
    # -------------------------------------------------

    payroll_items = (
        db.query(PayrollItem)
        .filter(
            PayrollItem.payroll_run_id == payroll_run_id
        )
        .all()
    )

    # -------------------------------------------------
    # Create CSV in memory
    # -------------------------------------------------

    buffer = BytesIO()

    text_buffer = buffer

    # Use StringIO first because csv.writer
    # works with text streams.
    from io import StringIO

    csv_buffer = StringIO()

    writer = csv.writer(
        csv_buffer
    )

    # -------------------------------------------------
    # Headers
    # -------------------------------------------------

    writer.writerow([
        "Staff No.",
        "Employee Name",
        "Department",
        "Designation",

        "Basic Salary",
        "Housing Allowance",
        "Transport Allowance",
        "Meal Allowance",
        "Utility Allowance",
        "Responsibility Allowance",
        "Other Allowances",

        "Gross Salary",

        "Employee Pension",
        "Employer Pension",

        "NHF",
        "NHIS",

        "Staff Debit",
        "Loan Repayment",
        "Other Deductions",

        "PAYE",

        "Total Deductions",
        "Net Salary"
    ])

    # -------------------------------------------------
    # Payroll data
    # -------------------------------------------------

    for payroll_item in payroll_items:

        employee = (
            db.query(Employee)
            .filter(
                Employee.id ==
                payroll_item.employee_id
            )
            .first()
        )

        employee_name = "Unknown Employee"

        if employee:

            employee_name = (
                f"{employee.first_name} "
                f"{employee.last_name}"
            )

        writer.writerow([
            employee.staff_no if employee else "",
            employee_name,
            employee.department if employee else "",
            employee.designation if employee else "",

            float(payroll_item.basic_salary or 0),
            float(payroll_item.housing_allowance or 0),
            float(payroll_item.transport_allowance or 0),
            float(payroll_item.meal_allowance or 0),
            float(payroll_item.utility_allowance or 0),
            float(payroll_item.responsibility_allowance or 0),
            float(payroll_item.other_allowances or 0),

            float(payroll_item.gross_salary or 0),

            float(payroll_item.employee_pension or 0),
            float(payroll_item.employer_pension or 0),

            float(payroll_item.nhf or 0),
            float(payroll_item.nhis or 0),

            float(payroll_item.staff_debit or 0),
            float(payroll_item.loan_repayment or 0),
            float(payroll_item.other_deductions or 0),

            float(payroll_item.paye or 0),

            float(payroll_item.total_deductions or 0),
            float(payroll_item.net_salary or 0)
        ])

    # -------------------------------------------------
    # Convert CSV text to bytes
    # -------------------------------------------------

    buffer = BytesIO(
        csv_buffer.getvalue().encode("utf-8-sig")
    )

    buffer.seek(0)

    # -------------------------------------------------
    # Filename
    # -------------------------------------------------

    filename = (
        f"Payroll_Register_"
        f"{payroll_run.period_year}_"
        f"{payroll_run.period_month:02d}.csv"
    )

    # -------------------------------------------------
    # Return CSV
    # -------------------------------------------------

    return StreamingResponse(
        buffer,
        media_type="text/csv",
        headers={
            "Content-Disposition":
                f'attachment; filename="{filename}"'
        }
    )

# =====================================================
# DOWNLOAD EMPLOYEE PAYSLIP AS PDF
# =====================================================

@router.get(
    "/payroll/view/{payroll_run_id}/payslip/{employee_id}/pdf"
)
def download_payslip_pdf(
    payroll_run_id: int,
    employee_id: int,
    db: Session = Depends(get_db)
):

    from io import BytesIO

    from fastapi.responses import StreamingResponse

    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_RIGHT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        SimpleDocTemplate,
        Paragraph,
        Spacer,
        Table,
        TableStyle
    )

    from app.models.employee import Employee

    # -------------------------------------------------
    # Find payroll run
    # -------------------------------------------------

    payroll_run = (
        db.query(PayrollRun)
        .filter(
            PayrollRun.id == payroll_run_id
        )
        .first()
    )

    if payroll_run is None:

        return HTMLResponse(
            content=(
                "<h1>Payroll Not Found</h1>"
                "<p>The requested payroll run does not exist.</p>"
            ),
            status_code=404
        )

    # -------------------------------------------------
    # Find payroll item
    # -------------------------------------------------

    payroll_item = (
        db.query(PayrollItem)
        .filter(
            PayrollItem.payroll_run_id == payroll_run_id,
            PayrollItem.employee_id == employee_id
        )
        .first()
    )

    if payroll_item is None:

        return HTMLResponse(
            content=(
                "<h1>Payslip Not Found</h1>"
                "<p>No payroll record was found for this employee.</p>"
            ),
            status_code=404
        )

    # -------------------------------------------------
    # Find employee
    # -------------------------------------------------

    employee = (
        db.query(Employee)
        .filter(
            Employee.id == employee_id
        )
        .first()
    )

    if employee is None:

        return HTMLResponse(
            content=(
                "<h1>Employee Not Found</h1>"
                "<p>The employee record does not exist.</p>"
            ),
            status_code=404
        )

    # -------------------------------------------------
    # Create PDF in memory
    # -------------------------------------------------

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "PayslipTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        fontSize=18,
        spaceAfter=4
    )

    subtitle_style = ParagraphStyle(
        "PayslipSubtitle",
        parent=styles["Normal"],
        alignment=TA_CENTER,
        fontSize=10,
        spaceAfter=12
    )

    right_style = ParagraphStyle(
        "Right",
        parent=styles["Normal"],
        alignment=TA_RIGHT
    )

    story = []

    # -------------------------------------------------
    # Header
    # -------------------------------------------------

    story.append(
        Paragraph(
            "OPTILEDGER AI",
            title_style
        )
    )

    story.append(
        Paragraph(
            "EMPLOYEE PAYSLIP",
            subtitle_style
        )
    )

    story.append(
        Paragraph(
            f"Payroll Period: "
            f"{payroll_run.period_month:02d}/"
            f"{payroll_run.period_year}",
            subtitle_style
        )
    )

    story.append(Spacer(1, 5 * mm))

    # -------------------------------------------------
    # Employee Information
    # -------------------------------------------------

    employee_name = (
        f"{employee.first_name} "
        f"{employee.last_name}"
    )

    employee_data = [
        [
            Paragraph("<b>Employee Name</b>", styles["Normal"]),
            employee_name,
            Paragraph("<b>Staff No.</b>", styles["Normal"]),
            employee.staff_no or "N/A"
        ],
        [
            Paragraph("<b>Department</b>", styles["Normal"]),
            employee.department or "N/A",
            Paragraph("<b>Designation</b>", styles["Normal"]),
            employee.designation or "N/A"
        ],
        [
            Paragraph("<b>Tax ID</b>", styles["Normal"]),
            employee.tax_id or "N/A",
            Paragraph("<b>Payroll Run</b>", styles["Normal"]),
            f"#{payroll_run.id}"
        ]
    ]

    employee_table = Table(
        employee_data,
        colWidths=[
            32 * mm,
            55 * mm,
            32 * mm,
            55 * mm
        ]
    )

    employee_table.setStyle(
        TableStyle([
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.5,
                colors.grey
            ),
            (
                "BACKGROUND",
                (0, 0),
                (0, -1),
                colors.whitesmoke
            ),
            (
                "BACKGROUND",
                (2, 0),
                (2, -1),
                colors.whitesmoke
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "MIDDLE"
            ),
            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                6
            ),
            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                6
            )
        ])
    )

    story.append(employee_table)

    story.append(Spacer(1, 8 * mm))

    # -------------------------------------------------
    # Earnings
    # -------------------------------------------------

    story.append(
        Paragraph(
            "<b>EARNINGS</b>",
            styles["Heading3"]
        )
    )

    earnings = [
        ["Description", "Amount (NGN)"],

        [
            "Basic Salary",
            f"{float(payroll_item.basic_salary or 0):,.2f}"
        ],

        [
            "Housing Allowance",
            f"{float(payroll_item.housing_allowance or 0):,.2f}"
        ],

        [
            "Transport Allowance",
            f"{float(payroll_item.transport_allowance or 0):,.2f}"
        ],

        [
            "Meal Allowance",
            f"{float(payroll_item.meal_allowance or 0):,.2f}"
        ],

        [
            "Utility Allowance",
            f"{float(payroll_item.utility_allowance or 0):,.2f}"
        ],

        [
            "Responsibility Allowance",
            f"{float(payroll_item.responsibility_allowance or 0):,.2f}"
        ],

        [
            "Other Allowances",
            f"{float(payroll_item.other_allowances or 0):,.2f}"
        ],

        [
            "Gross Salary",
            f"{float(payroll_item.gross_salary or 0):,.2f}"
        ]
    ]

    earnings_table = Table(
        earnings,
        colWidths=[
            125 * mm,
            45 * mm
        ]
    )

    earnings_table.setStyle(
        TableStyle([
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.5,
                colors.grey
            ),
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.lightgrey
            ),
            (
                "FONTNAME",
                (0, 0),
                (-1, 0),
                "Helvetica-Bold"
            ),
            (
                "FONTNAME",
                (0, -1),
                (-1, -1),
                "Helvetica-Bold"
            ),
            (
                "ALIGN",
                (1, 1),
                (1, -1),
                "RIGHT"
            ),
            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                5
            ),
            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                5
            )
        ])
    )

    story.append(earnings_table)

    story.append(Spacer(1, 8 * mm))

    # -------------------------------------------------
    # Deductions
    # -------------------------------------------------

    story.append(
        Paragraph(
            "<b>DEDUCTIONS</b>",
            styles["Heading3"]
        )
    )

    deductions = [
        ["Description", "Amount (NGN)"],

        [
            "PAYE",
            f"{float(payroll_item.paye or 0):,.2f}"
        ],

        [
            "Employee Pension",
            f"{float(payroll_item.employee_pension or 0):,.2f}"
        ],

        [
            "NHF",
            f"{float(payroll_item.nhf or 0):,.2f}"
        ],

        [
            "NHIS",
            f"{float(payroll_item.nhis or 0):,.2f}"
        ],

        [
            "Staff Debit",
            f"{float(payroll_item.staff_debit or 0):,.2f}"
        ],

        [
            "Loan Repayment",
            f"{float(payroll_item.loan_repayment or 0):,.2f}"
        ],

        [
            "Other Deductions",
            f"{float(payroll_item.other_deductions or 0):,.2f}"
        ],

        [
            "Total Deductions",
            f"{float(payroll_item.total_deductions or 0):,.2f}"
        ]
    ]

    deductions_table = Table(
        deductions,
        colWidths=[
            125 * mm,
            45 * mm
        ]
    )

    deductions_table.setStyle(
        TableStyle([
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.5,
                colors.grey
            ),
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.lightgrey
            ),
            (
                "FONTNAME",
                (0, 0),
                (-1, 0),
                "Helvetica-Bold"
            ),
            (
                "FONTNAME",
                (0, -1),
                (-1, -1),
                "Helvetica-Bold"
            ),
            (
                "ALIGN",
                (1, 1),
                (1, -1),
                "RIGHT"
            ),
            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                5
            ),
            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                5
            )
        ])
    )

    story.append(deductions_table)

    story.append(Spacer(1, 8 * mm))

    # -------------------------------------------------
    # Net Salary
    # -------------------------------------------------

    net_salary = float(
        payroll_item.net_salary or 0
    )

    net_table = Table(
        [
            [
                Paragraph(
                    "<b>NET SALARY</b>",
                    styles["Heading3"]
                ),
                Paragraph(
                    f"<b>NGN {net_salary:,.2f}</b>",
                    right_style
                )
            ]
        ],
        colWidths=[
            90 * mm,
            80 * mm
        ]
    )

    net_table.setStyle(
        TableStyle([
            (
                "BOX",
                (0, 0),
                (-1, -1),
                1,
                colors.green
            ),
            (
                "BACKGROUND",
                (0, 0),
                (-1, -1),
                colors.whitesmoke
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "MIDDLE"
            ),
            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                10
            ),
            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                10
            )
        ])
    )

    story.append(net_table)

    story.append(Spacer(1, 8 * mm))

    # -------------------------------------------------
    # Employer Pension
    # -------------------------------------------------

    employer_pension = float(
        payroll_item.employer_pension or 0
    )

    story.append(
        Paragraph(
            f"Employer Pension Contribution: "
            f"NGN {employer_pension:,.2f}",
            styles["Normal"]
        )
    )

    story.append(Spacer(1, 12 * mm))

    story.append(
        Paragraph(
            "This payslip was generated by OptiLedger AI.",
            subtitle_style
        )
    )

    # -------------------------------------------------
    # Build PDF
    # -------------------------------------------------

    document.build(story)

    buffer.seek(0)

    # -------------------------------------------------
    # Filename
    # -------------------------------------------------

    safe_staff_no = (
        employee.staff_no
        or f"employee_{employee.id}"
    )

    filename = (
        f"Payslip_"
        f"{safe_staff_no}_"
        f"{payroll_run.period_year}_"
        f"{payroll_run.period_month:02d}.pdf"
    )

    # -------------------------------------------------
    # Return PDF
    # -------------------------------------------------

    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={
            "Content-Disposition":
                f'attachment; filename="{filename}"'
        }
    )
# =====================================================
# DOWNLOAD PAYROLL REGISTER AS PDF
# =====================================================

@router.get(
    "/payroll/view/{payroll_run_id}/register/pdf"
)
def download_payroll_register_pdf(
    payroll_run_id: int,
    db: Session = Depends(get_db)
):

    from io import BytesIO

    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import (
        getSampleStyleSheet,
        ParagraphStyle
    )
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        SimpleDocTemplate,
        Paragraph,
        Spacer,
        Table,
        TableStyle
    )

    # -------------------------------------------------
    # Find payroll run
    # -------------------------------------------------

    payroll_run = (
        db.query(PayrollRun)
        .filter(
            PayrollRun.id == payroll_run_id
        )
        .first()
    )

    if payroll_run is None:

        return HTMLResponse(
            content=(
                "<h1>Payroll Not Found</h1>"
                "<p>The requested payroll run does not exist.</p>"
            ),
            status_code=404
        )

    # -------------------------------------------------
    # Get payroll items
    # -------------------------------------------------

    payroll_items = (
        db.query(PayrollItem)
        .filter(
            PayrollItem.payroll_run_id == payroll_run.id
        )
        .all()
    )

    # -------------------------------------------------
    # Create PDF in memory
    # -------------------------------------------------

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        rightMargin=10 * mm,
        leftMargin=10 * mm,
        topMargin=10 * mm,
        bottomMargin=10 * mm
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "RegisterTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        fontSize=16,
        spaceAfter=4
    )

    subtitle_style = ParagraphStyle(
        "RegisterSubtitle",
        parent=styles["Normal"],
        alignment=TA_CENTER,
        fontSize=9,
        spaceAfter=8
    )

    cell_style = ParagraphStyle(
        "RegisterCell",
        parent=styles["Normal"],
        fontSize=6.5,
        leading=8
    )

    header_style = ParagraphStyle(
        "RegisterHeader",
        parent=styles["Normal"],
        fontSize=6.5,
        leading=7,
        textColor=colors.white,
        alignment=TA_CENTER
    )

    # -------------------------------------------------
    # Story
    # -------------------------------------------------

    story = []

    story.append(
        Paragraph(
            "OPTILEDGER AI",
            title_style
        )
    )

    story.append(
        Paragraph(
            "PAYROLL REGISTER",
            subtitle_style
        )
    )

    story.append(
        Paragraph(
            f"Payroll Period: "
            f"{payroll_run.period_month:02d}/"
            f"{payroll_run.period_year}",
            subtitle_style
        )
    )

    story.append(
        Spacer(
            1,
            4 * mm
        )
    )

    # -------------------------------------------------
    # Table headers
    # -------------------------------------------------

    headers = [
        "S/N",
        "Staff No.",
        "Employee",
        "Department",
        "Basic",
        "Housing",
        "Transport",
        "Meal",
        "Other Allow.",
        "Gross",
        "Employee Pension",
        "Employer Pension",
        "NHF",
        "NHIS",
        "Taxable Income",
        "PAYE",
        "Staff Debit",
        "Loan",
        "Other Ded.",
        "Total Ded.",
        "Net Salary"
    ]

    table_data = [
        [
            Paragraph(
                f"<b>{header}</b>",
                header_style
            )
            for header in headers
        ]
    ]

    # -------------------------------------------------
    # Payroll records
    # -------------------------------------------------

    for serial_number, item in enumerate(
        payroll_items,
        start=1
    ):

        employee = (
            db.query(Employee)
            .filter(
                Employee.id == item.employee_id
            )
            .first()
        )

        if employee is not None:

            employee_name = (
                f"{employee.first_name} "
                f"{employee.last_name}"
            )

            staff_no = employee.staff_no or ""
            department = employee.department or ""

        else:

            employee_name = "Unknown Employee"
            staff_no = ""
            department = ""

        table_data.append([
            Paragraph(
                str(serial_number),
                cell_style
            ),

            Paragraph(
                staff_no,
                cell_style
            ),

            Paragraph(
                employee_name,
                cell_style
            ),

            Paragraph(
                department,
                cell_style
            ),

            f"{float(item.basic_salary or 0):,.2f}",
            f"{float(item.housing_allowance or 0):,.2f}",
            f"{float(item.transport_allowance or 0):,.2f}",
            f"{float(item.meal_allowance or 0):,.2f}",
            f"{float(item.other_allowances or 0):,.2f}",

            f"{float(item.gross_salary or 0):,.2f}",

            f"{float(item.employee_pension or 0):,.2f}",
            f"{float(item.employer_pension or 0):,.2f}",

            f"{float(item.nhf or 0):,.2f}",
            f"{float(item.nhis or 0):,.2f}",

            f"{float(item.taxable_income or 0):,.2f}",

            f"{float(item.paye or 0):,.2f}",

            f"{float(item.staff_debit or 0):,.2f}",
            f"{float(item.loan_repayment or 0):,.2f}",
            f"{float(item.other_deductions or 0):,.2f}",

            f"{float(item.total_deductions or 0):,.2f}",

            f"{float(item.net_salary or 0):,.2f}"
        ])

    # -------------------------------------------------
    # Totals
    # -------------------------------------------------

    totals = [
        "",
        "",
        "TOTAL",
        "",
        f"{float(payroll_run.total_gross or 0):,.2f}",
        "",
        "",
        "",
        "",
        f"{float(payroll_run.total_gross or 0):,.2f}",
        f"{float(payroll_run.total_employee_pension or 0):,.2f}",
        f"{float(payroll_run.total_employer_pension or 0):,.2f}",
        f"{float(payroll_run.total_nhf or 0):,.2f}",
        f"{float(payroll_run.total_nhis or 0):,.2f}",
        "",
        f"{float(payroll_run.total_paye or 0):,.2f}",
        f"{float(payroll_run.total_staff_debit or 0):,.2f}",
        f"{float(payroll_run.total_loan_repayment or 0):,.2f}",
        f"{float(payroll_run.total_other_deductions or 0):,.2f}",
        f"{float(payroll_run.total_deductions or 0):,.2f}",
        f"{float(payroll_run.total_net or 0):,.2f}"
    ]

    table_data.append(totals)

    # -------------------------------------------------
    # Column widths
    # -------------------------------------------------

    column_widths = [
        9 * mm,
        17 * mm,
        30 * mm,
        25 * mm,
        20 * mm,
        20 * mm,
        20 * mm,
        18 * mm,
        20 * mm,
        21 * mm,
        22 * mm,
        22 * mm,
        17 * mm,
        17 * mm,
        22 * mm,
        20 * mm,
        20 * mm,
        18 * mm,
        20 * mm,
        20 * mm,
        21 * mm
    ]

    payroll_table = Table(
        table_data,
        colWidths=column_widths,
        repeatRows=1
    )

    # -------------------------------------------------
    # Table styling
    # -------------------------------------------------

    payroll_table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.HexColor("#1F4E78")
            ),

            (
                "TEXTCOLOR",
                (0, 0),
                (-1, 0),
                colors.white
            ),

            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.35,
                colors.grey
            ),

            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "MIDDLE"
            ),

            (
                "ALIGN",
                (0, 1),
                (0, -1),
                "CENTER"
            ),

            (
                "ALIGN",
                (4, 1),
                (-1, -1),
                "RIGHT"
            ),

            (
                "FONTNAME",
                (0, -1),
                (-1, -1),
                "Helvetica-Bold"
            ),

            (
                "BACKGROUND",
                (0, -1),
                (-1, -1),
                colors.HexColor("#D9EAF7")
            ),

            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                3
            ),

            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                3
            )
        ])
    )

    story.append(
        payroll_table
    )

    story.append(
        Spacer(
            1,
            5 * mm
        )
    )

    story.append(
        Paragraph(
            "Generated by OptiLedger AI",
            subtitle_style
        )
    )

    # -------------------------------------------------
    # Build PDF
    # -------------------------------------------------

    document.build(
        story
    )

    buffer.seek(0)

    # -------------------------------------------------
    # Filename
    # -------------------------------------------------

    filename = (
        f"Payroll_Register_"
        f"{payroll_run.period_year}_"
        f"{payroll_run.period_month:02d}.pdf"
    )

    # -------------------------------------------------
    # Return PDF
    # -------------------------------------------------

    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={
            "Content-Disposition":
                f'attachment; filename="{filename}"'
        }
    )
