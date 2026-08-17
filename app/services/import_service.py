import pandas as pd

from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.models.employee import Employee


# =====================================================
# REQUIRED EXCEL COLUMNS
# =====================================================

REQUIRED_COLUMNS = [
    "staff_no",
    "first_name",
    "last_name",
    "email",
    "department",
    "designation",
    "annual_salary",
    "tax_id"
]


# =====================================================
# IMPORT EMPLOYEES
# =====================================================

def import_employees(
    db: Session,
    file: UploadFile
):

    # -------------------------------------------------
    # Validate file type
    # -------------------------------------------------

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="No file was selected."
        )

    if not file.filename.lower().endswith(
        (".xlsx", ".xls")
    ):
        raise HTTPException(
            status_code=400,
            detail="Please upload an Excel file."
        )


    # -------------------------------------------------
    # Read Excel file
    # -------------------------------------------------

    try:

        df = pd.read_excel(file.file)

    except Exception as error:

        raise HTTPException(
            status_code=400,
            detail="Unable to read Excel file."
        ) from error


    # -------------------------------------------------
    # Check required columns
    # -------------------------------------------------

    missing = [
        column
        for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing:

        raise HTTPException(
            status_code=400,
            detail=(
                "Missing columns: "
                + ", ".join(missing)
            )
        )


    # -------------------------------------------------
    # Remove completely empty rows
    # -------------------------------------------------

    df = df.dropna(
        how="all"
    )


    imported = 0
    skipped = []


    # -------------------------------------------------
    # Process each row
    # -------------------------------------------------

    for index, row in df.iterrows():

        excel_row = index + 2


        # ---------------------------------------------
        # Staff Number
        # ---------------------------------------------

        staff_no = row["staff_no"]

        if pd.isna(staff_no):

            skipped.append(
                f"Row {excel_row}: Staff Number is required"
            )

            continue

        staff_no = str(
            staff_no
        ).strip()


        if not staff_no:

            skipped.append(
                f"Row {excel_row}: Staff Number is required"
            )

            continue


        # ---------------------------------------------
        # First Name
        # ---------------------------------------------

        first_name = row["first_name"]

        if pd.isna(first_name):

            skipped.append(
                f"Row {excel_row}: First Name is required"
            )

            continue

        first_name = str(
            first_name
        ).strip()


        # ---------------------------------------------
        # Last Name
        # ---------------------------------------------

        last_name = row["last_name"]

        if pd.isna(last_name):

            skipped.append(
                f"Row {excel_row}: Last Name is required"
            )

            continue

        last_name = str(
            last_name
        ).strip()


        # ---------------------------------------------
        # Email
        # ---------------------------------------------

        email = row["email"]

        if pd.isna(email):

            email = None

        else:

            email = str(
                email
            ).strip()

            if not email:
                email = None


        # ---------------------------------------------
        # Department
        # ---------------------------------------------

        department = row["department"]

        if pd.isna(department):

            department = None

        else:

            department = str(
                department
            ).strip()

            if not department:
                department = None


        # ---------------------------------------------
        # Designation
        # ---------------------------------------------

        designation = row["designation"]

        if pd.isna(designation):

            designation = None

        else:

            designation = str(
                designation
            ).strip()

            if not designation:
                designation = None


        # ---------------------------------------------
        # Annual Salary
        # ---------------------------------------------

        salary = row["annual_salary"]

        if pd.isna(salary):

            skipped.append(
                f"Row {excel_row}: Annual Salary is required"
            )

            continue


        try:

            annual_salary = float(
                salary
            )

        except (
            ValueError,
            TypeError
        ):

            skipped.append(
                f"Row {excel_row}: Invalid Annual Salary"
            )

            continue


        if annual_salary < 0:

            skipped.append(
                f"Row {excel_row}: Annual Salary cannot be negative"
            )

            continue


        # ---------------------------------------------
        # Tax ID
        # ---------------------------------------------

        tax_id = row["tax_id"]

        if pd.isna(tax_id):

            tax_id = None

        else:

            tax_id = str(
                tax_id
            ).strip()

            if not tax_id:
                tax_id = None


        # ---------------------------------------------
        # Check duplicate Staff Number
        # ---------------------------------------------

        existing_staff = (
            db.query(Employee)
            .filter(
                Employee.staff_no == staff_no
            )
            .first()
        )


        if existing_staff:

            skipped.append(
                f"Row {excel_row}: Staff Number already exists"
            )

            continue


        # ---------------------------------------------
        # Check duplicate Email
        # ---------------------------------------------

        if email:

            existing_email = (
                db.query(Employee)
                .filter(
                    Employee.email == email
                )
                .first()
            )


            if existing_email:

                skipped.append(
                    f"Row {excel_row}: Email already exists"
                )

                continue


        # ---------------------------------------------
        # Create Employee
        # ---------------------------------------------

        employee = Employee(

            staff_no=staff_no,

            first_name=first_name,

            last_name=last_name,

            email=email,

            department=department,

            designation=designation,

            annual_salary=annual_salary,

            tax_id=tax_id,

            is_active=True

        )


        db.add(employee)

        imported += 1


    # -------------------------------------------------
    # Save imported employees
    # -------------------------------------------------

    try:

        db.commit()

    except Exception as error:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to save imported employees."
        ) from error


    # -------------------------------------------------
    # Return import result
    # -------------------------------------------------

    return {

        "imported": imported,

        "skipped": skipped

    }
