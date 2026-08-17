from fastapi import APIRouter, Depends, Request
from fastapi.templating import Jinja2Templates
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.core.dependencies import get_current_user

from app.models.user import User
from app.models.payroll import PayrollRun, PayrollItem
from app.models.employee import Employee

import csv
import io

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.lib.units import mm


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
# HELPER - GET PAYROLL
# ============================================================

def get_selected_payroll(
    db: Session,
    payroll_run_id: int | None = None
):

    payroll_runs = (
        db.query(PayrollRun)
        .order_by(
            PayrollRun.period_year.desc(),
            PayrollRun.period_month.desc()
        )
        .all()
    )

    selected_payroll = None

    if payroll_run_id is not None:

        selected_payroll = (
            db.query(PayrollRun)
            .filter(
                PayrollRun.id == payroll_run_id
            )
            .first()
        )

    if selected_payroll is None and payroll_runs:

        selected_payroll = payroll_runs[0]

    return payroll_runs, selected_payroll


# ============================================================
# HELPER - GET PAYROLL ITEMS
# ============================================================

def get_payroll_items(
    db: Session,
    payroll_run_id: int
):

    rows = (
        db.query(
            PayrollItem,
            Employee
        )
        .join(
            Employee,
            Employee.id == PayrollItem.employee_id
        )
        .filter(
            PayrollItem.payroll_run_id == payroll_run_id
        )
        .order_by(
            Employee.first_name,
            Employee.last_name
        )
        .all()
    )

    return rows


# ============================================================
# FILING & EXPORT CENTRE
# ============================================================

@router.get("/reports/filing-exports")
def filing_exports(
    request: Request,
    payroll_run_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    payroll_runs, selected_payroll = get_selected_payroll(
        db,
        payroll_run_id
    )

    return templates.TemplateResponse(
        request=request,
        name="filing_exports.html",
        context={
            "request": request,
            "active_page": "reports",
            "current_user": current_user,
            "payroll_runs": payroll_runs,
            "selected_payroll": selected_payroll,
        }
    )


# ============================================================
# CSV EXPORT
# ============================================================

@router.get("/reports/filing-exports/csv")
def export_payroll_csv(
    payroll_run_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    payroll = (
        db.query(PayrollRun)
        .filter(
            PayrollRun.id == payroll_run_id
        )
        .first()
    )

    if payroll is None:

        return StreamingResponse(
            io.BytesIO(
                b"Payroll run not found."
            ),
            media_type="text/plain",
            status_code=404
        )

    rows = get_payroll_items(
        db,
        payroll_run_id
    )

    output = io.StringIO()

    writer = csv.writer(output)

    # --------------------------------------------------------
    # CSV HEADER
    # --------------------------------------------------------

    writer.writerow([
        "Staff No",
        "Employee",
        "Basic Salary",
        "Housing Allowance",
        "Transport Allowance",
        "Meal Allowance",
        "Utility Allowance",
        "Responsibility Allowance",
        "Other Allowances",
        "Gross Salary",
        "Pensionable Emoluments",
        "Employee Pension",
        "Employer Pension",
        "PAYE",
        "NHF",
        "NHIS",
        "Staff Debit",
        "Loan Repayment",
        "Other Deductions",
        "Total Deductions",
        "Net Salary",
    ])

    # --------------------------------------------------------
    # DATA
    # --------------------------------------------------------

    for item, employee in rows:

        writer.writerow([
            employee.staff_no,
            f"{employee.first_name} {employee.last_name}",

            float(item.basic_salary or 0),
            float(item.housing_allowance or 0),
            float(item.transport_allowance or 0),
            float(item.meal_allowance or 0),
            float(item.utility_allowance or 0),
            float(item.responsibility_allowance or 0),
            float(item.other_allowances or 0),

            float(item.gross_salary or 0),

            float(item.pensionable_emoluments or 0),
            float(item.employee_pension or 0),
            float(item.employer_pension or 0),

            float(item.paye or 0),
            float(item.nhf or 0),
            float(item.nhis or 0),

            float(item.staff_debit or 0),
            float(item.loan_repayment or 0),
            float(item.other_deductions or 0),

            float(item.total_deductions or 0),
            float(item.net_salary or 0),
        ])

    output.seek(0)

    filename = (
        f"payroll_{payroll.period_month:02d}_"
        f"{payroll.period_year}.csv"
    )

    return StreamingResponse(
        iter([
            output.getvalue().encode("utf-8-sig")
        ]),
        media_type="text/csv",
        headers={
            "Content-Disposition":
                f'attachment; filename="{filename}"'
        }
    )


# ============================================================
# EXCEL EXPORT
# ============================================================

@router.get("/reports/filing-exports/excel")
def export_payroll_excel(
    payroll_run_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    payroll = (
        db.query(PayrollRun)
        .filter(
            PayrollRun.id == payroll_run_id
        )
        .first()
    )

    if payroll is None:

        return StreamingResponse(
            io.BytesIO(
                b"Payroll run not found."
            ),
            media_type="text/plain",
            status_code=404
        )

    rows = get_payroll_items(
        db,
        payroll_run_id
    )

    workbook = Workbook()

    worksheet = workbook.active
    worksheet.title = "Payroll Export"

    # --------------------------------------------------------
    # TITLE
    # --------------------------------------------------------

    worksheet.merge_cells(
        "A1:U1"
    )

    worksheet["A1"] = (
        "OptiLedger AI - Payroll Export"
    )

    worksheet["A1"].font = Font(
        bold=True,
        size=16
    )

    worksheet["A1"].alignment = Alignment(
        horizontal="center"
    )

    # --------------------------------------------------------
    # PERIOD
    # --------------------------------------------------------

    worksheet.merge_cells(
        "A2:U2"
    )

    worksheet["A2"] = (
        f"Payroll Period: "
        f"{payroll.period_month:02d}/"
        f"{payroll.period_year}"
    )

    worksheet["A2"].font = Font(
        bold=True
    )

    worksheet["A2"].alignment = Alignment(
        horizontal="center"
    )

    # --------------------------------------------------------
    # HEADER
    # --------------------------------------------------------

    headers = [
        "Staff No",
        "Employee",
        "Basic Salary",
        "Housing Allowance",
        "Transport Allowance",
        "Meal Allowance",
        "Utility Allowance",
        "Responsibility Allowance",
        "Other Allowances",
        "Gross Salary",
        "Pensionable Emoluments",
        "Employee Pension",
        "Employer Pension",
        "PAYE",
        "NHF",
        "NHIS",
        "Staff Debit",
        "Loan Repayment",
        "Other Deductions",
        "Total Deductions",
        "Net Salary",
    ]

    header_row = 4

    for column_index, header in enumerate(
        headers,
        start=1
    ):

        cell = worksheet.cell(
            row=header_row,
            column=column_index
        )

        cell.value = header

        cell.font = Font(
            bold=True,
            color="FFFFFF"
        )

        cell.fill = PatternFill(
            fill_type="solid",
            fgColor="1F4E78"
        )

        cell.alignment = Alignment(
            horizontal="center",
            vertical="center"
        )

    # --------------------------------------------------------
    # DATA
    # --------------------------------------------------------

    current_row = 5

    for item, employee in rows:

        values = [
            employee.staff_no,
            f"{employee.first_name} {employee.last_name}",

            float(item.basic_salary or 0),
            float(item.housing_allowance or 0),
            float(item.transport_allowance or 0),
            float(item.meal_allowance or 0),
            float(item.utility_allowance or 0),
            float(item.responsibility_allowance or 0),
            float(item.other_allowances or 0),

            float(item.gross_salary or 0),

            float(item.pensionable_emoluments or 0),
            float(item.employee_pension or 0),
            float(item.employer_pension or 0),

            float(item.paye or 0),
            float(item.nhf or 0),
            float(item.nhis or 0),

            float(item.staff_debit or 0),
            float(item.loan_repayment or 0),
            float(item.other_deductions or 0),

            float(item.total_deductions or 0),
            float(item.net_salary or 0),
        ]

        for column_index, value in enumerate(
            values,
            start=1
        ):

            cell = worksheet.cell(
                row=current_row,
                column=column_index
            )

            cell.value = value

            if column_index >= 3:

                cell.number_format = (
                    "#,##0.00"
                )

        current_row += 1

    # --------------------------------------------------------
    # COLUMN WIDTHS
    # --------------------------------------------------------

    widths = [
        14,
        28,
        16,
        18,
        20,
        16,
        18,
        24,
        18,
        18,
        22,
        18,
        18,
        16,
        16,
        16,
        16,
        18,
        18,
        20,
        18,
    ]

    for index, width in enumerate(
        widths,
        start=1
    ):

        worksheet.column_dimensions[
            get_column_letter(index)
        ].width = width

    worksheet.freeze_panes = "A5"

    worksheet.auto_filter.ref = (
        f"A4:U{current_row - 1}"
    )

    # --------------------------------------------------------
    # OUTPUT
    # --------------------------------------------------------

    output = io.BytesIO()

    workbook.save(output)

    output.seek(0)

    filename = (
        f"payroll_{payroll.period_month:02d}_"
        f"{payroll.period_year}.xlsx"
    )

    return StreamingResponse(
        output,
        media_type=(
            "application/vnd.openxmlformats-"
            "officedocument.spreadsheetml.sheet"
        ),
        headers={
            "Content-Disposition":
                f'attachment; filename="{filename}"'
        }
    )


# ============================================================
# PDF EXPORT
# ============================================================

@router.get("/reports/filing-exports/pdf")
def export_payroll_pdf(
    payroll_run_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    # --------------------------------------------------------
    # GET PAYROLL
    # --------------------------------------------------------

    payroll = (
        db.query(PayrollRun)
        .filter(
            PayrollRun.id == payroll_run_id
        )
        .first()
    )

    if payroll is None:

        return StreamingResponse(
            io.BytesIO(
                b"Payroll run not found."
            ),
            media_type="text/plain",
            status_code=404
        )

    # --------------------------------------------------------
    # GET PAYROLL ITEMS
    # --------------------------------------------------------

    rows = get_payroll_items(
        db,
        payroll_run_id
    )

    # --------------------------------------------------------
    # PDF BUFFER
    # --------------------------------------------------------

    output = io.BytesIO()

    document = SimpleDocTemplate(
        output,
        pagesize=landscape(A4),
        rightMargin=10 * mm,
        leftMargin=10 * mm,
        topMargin=12 * mm,
        bottomMargin=14 * mm,
        title="OptiLedger AI Payroll Filing Export",
        author="OptiLedger AI",
    )

    # --------------------------------------------------------
    # STYLES
    # --------------------------------------------------------

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "PDFTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=18,
        leading=22,
        alignment=TA_CENTER,
        spaceAfter=4,
    )

    subtitle_style = ParagraphStyle(
        "PDFSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=13,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#666666"),
        spaceAfter=4,
    )

    currency_style = ParagraphStyle(
        "Currency",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        leading=10,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#555555"),
        spaceAfter=10,
    )

    period_style = ParagraphStyle(
        "Period",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=11,
        alignment=TA_LEFT,
        spaceAfter=8,
    )

    section_style = ParagraphStyle(
        "Section",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=14,
        textColor=colors.HexColor("#1F4E78"),
        spaceBefore=6,
        spaceAfter=6,
    )

    small_style = ParagraphStyle(
        "Small",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7.5,
        leading=9,
    )

    footer_style = ParagraphStyle(
        "Footer",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7,
        leading=9,
        textColor=colors.HexColor("#666666"),
    )

    # --------------------------------------------------------
    # NUMBER FORMATTER
    # --------------------------------------------------------

    def amount(value):

        return f"{float(value or 0):,.2f}"

    # --------------------------------------------------------
    # PAGE FOOTER
    # --------------------------------------------------------

    def add_page_number(
        canvas,
        doc
    ):

        canvas.saveState()

        page_width, page_height = landscape(A4)

        canvas.setStrokeColor(
            colors.HexColor("#D9E2F3")
        )

        canvas.setLineWidth(
            0.5
        )

        canvas.line(
            10 * mm,
            9 * mm,
            page_width - 10 * mm,
            9 * mm
        )

        canvas.setFont(
            "Helvetica",
            7
        )

        canvas.setFillColor(
            colors.HexColor("#666666")
        )

        canvas.drawString(
            10 * mm,
            5 * mm,
            "OptiLedger AI - Payroll Filing & Export Report"
        )

        canvas.drawRightString(
            page_width - 10 * mm,
            5 * mm,
            f"Page {doc.page}"
        )

        canvas.restoreState()

    # --------------------------------------------------------
    # STORY
    # --------------------------------------------------------

    story = []

    # --------------------------------------------------------
    # REPORT HEADER
    # --------------------------------------------------------

    story.append(
        Paragraph(
            "OptiLedger AI",
            title_style
        )
    )

    story.append(
        Paragraph(
            "Payroll Filing & Export Report",
            subtitle_style
        )
    )

    story.append(
        Paragraph(
            "Currency: Nigerian Naira (NGN)",
            currency_style
        )
    )

    story.append(
        Paragraph(
            f"<b>Payroll Period:</b> "
            f"{payroll.period_month:02d}/"
            f"{payroll.period_year}"
            f"&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;"
            f"<b>Status:</b> "
            f"{(payroll.status or 'draft').title()}",
            period_style
        )
    )

    # --------------------------------------------------------
    # PAYROLL SUMMARY
    # --------------------------------------------------------

    story.append(
        Paragraph(
            "Payroll Summary",
            section_style
        )
    )

    summary_data = [
        [
            "Employees",
            "Gross Payroll",
            "PAYE",
            "Employee Pension",
            "Employer Pension",
            "NHF",
            "NHIS",
            "Total Deductions",
            "Net Payroll",
        ],
        [
            str(
                payroll.employee_count or 0
            ),

            amount(
                payroll.total_gross
            ),

            amount(
                payroll.total_paye
            ),

            amount(
                payroll.total_employee_pension
            ),

            amount(
                payroll.total_employer_pension
            ),

            amount(
                payroll.total_nhf
            ),

            amount(
                payroll.total_nhis
            ),

            amount(
                payroll.total_deductions
            ),

            amount(
                payroll.total_net
            ),
        ],
    ]

    summary_table = Table(
        summary_data,
        repeatRows=1,
        colWidths=[
            22 * mm,
            32 * mm,
            28 * mm,
            34 * mm,
            34 * mm,
            28 * mm,
            28 * mm,
            34 * mm,
            32 * mm,
        ],
    )

    summary_table.setStyle(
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
                "FONTNAME",
                (0, 0),
                (-1, 0),
                "Helvetica-Bold"
            ),
            (
                "ALIGN",
                (0, 0),
                (-1, 0),
                "CENTER"
            ),
            (
                "ALIGN",
                (0, 1),
                (-1, 1),
                "RIGHT"
            ),
            (
                "ALIGN",
                (0, 1),
                (0, 1),
                "CENTER"
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "MIDDLE"
            ),
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.5,
                colors.HexColor("#B7C9D6")
            ),
            (
                "BACKGROUND",
                (0, 1),
                (-1, 1),
                colors.HexColor("#F4F7FA")
            ),
            (
                "FONTNAME",
                (0, 1),
                (-1, 1),
                "Helvetica-Bold"
            ),
            (
                "FONTSIZE",
                (0, 0),
                (-1, -1),
                7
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
            ),
        ])
    )

    story.append(
        summary_table
    )

    story.append(
        Spacer(1, 10)
    )

    # --------------------------------------------------------
    # EMPLOYEE PAYROLL SCHEDULE
    # --------------------------------------------------------

    story.append(
        Paragraph(
            "Employee Payroll & Statutory Schedule",
            section_style
        )
    )

    employee_data = [
        [
            "Staff No",
            "Employee",
            "Gross",
            "PAYE",
            "Emp. Pension",
            "NHF",
            "NHIS",
            "Staff Debit",
            "Loan",
            "Other",
            "Total Ded.",
            "Net Salary",
        ]
    ]

    for item, employee in rows:

        employee_data.append([
            employee.staff_no,

            Paragraph(
                f"{employee.first_name} "
                f"{employee.last_name}",
                small_style
            ),

            amount(
                item.gross_salary
            ),

            amount(
                item.paye
            ),

            amount(
                item.employee_pension
            ),

            amount(
                item.nhf
            ),

            amount(
                item.nhis
            ),

            amount(
                item.staff_debit
            ),

            amount(
                item.loan_repayment
            ),

            amount(
                item.other_deductions
            ),

            amount(
                item.total_deductions
            ),

            amount(
                item.net_salary
            ),
        ])

    employee_table = Table(
        employee_data,
        repeatRows=1,
        colWidths=[
            21 * mm,
            43 * mm,
            27 * mm,
            27 * mm,
            30 * mm,
            25 * mm,
            25 * mm,
            28 * mm,
            27 * mm,
            27 * mm,
            31 * mm,
            31 * mm,
        ],
    )

    employee_table.setStyle(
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
                "FONTNAME",
                (0, 0),
                (-1, 0),
                "Helvetica-Bold"
            ),
            (
                "FONTSIZE",
                (0, 0),
                (-1, 0),
                6.5
            ),
            (
                "FONTSIZE",
                (0, 1),
                (-1, -1),
                6.5
            ),
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.35,
                colors.HexColor("#C5CED6")
            ),
            (
                "ALIGN",
                (0, 0),
                (1, -1),
                "LEFT"
            ),
            (
                "ALIGN",
                (2, 1),
                (-1, -1),
                "RIGHT"
            ),
            (
                "ALIGN",
                (0, 0),
                (-1, 0),
                "CENTER"
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "MIDDLE"
            ),
            (
                "ROWBACKGROUNDS",
                (0, 1),
                (-1, -1),
                [
                    colors.white,
                    colors.HexColor("#F7F9FB")
                ]
            ),
            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                4
            ),
            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                4
            ),
        ])
    )

    story.append(
        employee_table
    )

    story.append(
        Spacer(1, 10)
    )

    # --------------------------------------------------------
    # REPORT NOTES
    # --------------------------------------------------------

    story.append(
        Paragraph(
            "Report Notes",
            section_style
        )
    )

    story.append(
        Paragraph(
            "All monetary amounts in this report are stated in "
            "Nigerian Naira (NGN).",
            footer_style
        )
    )

    story.append(
        Paragraph(
            "This report is generated from the selected payroll "
            "run and is intended for payroll review, statutory "
            "filing preparation, reconciliation and official "
            "record keeping.",
            footer_style
        )
    )

    story.append(
        Spacer(1, 4)
    )

    story.append(
        Paragraph(
            "Generated by OptiLedger AI Payroll Management System.",
            footer_style
        )
    )

    # --------------------------------------------------------
    # BUILD PDF
    # --------------------------------------------------------

    document.build(
        story,
        onFirstPage=add_page_number,
        onLaterPages=add_page_number
    )

    output.seek(0)

    # --------------------------------------------------------
    # FILE NAME
    # --------------------------------------------------------

    filename = (
        f"payroll_filing_"
        f"{payroll.period_month:02d}_"
        f"{payroll.period_year}.pdf"
    )

    # --------------------------------------------------------
    # RESPONSE
    # --------------------------------------------------------

    return StreamingResponse(
        output,
        media_type="application/pdf",
        headers={
            "Content-Disposition":
                f'attachment; filename="{filename}"'
        }
    )
