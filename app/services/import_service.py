import pandas as pd

from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.models.employee import Employee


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


def import_employees(db: Session, file: UploadFile):

    if not file.filename.endswith((".xlsx", ".xls")):
        raise HTTPException(
            status_code=400,
            detail="Please upload an Excel file."
        )

    try:

        df = pd.read_excel(file.file)

    except Exception:

        raise HTTPException(
            status_code=400,
            detail="Unable to read Excel file."
        )

    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]

    if missing:
        raise HTTPException(
            status_code=400,
            detail=f"Missing columns: {', '.join(missing)}"
        )

    imported = 0
    skipped = []

    for index, row in df.iterrows():

        exists = db.query(Employee).filter(
            Employee.staff_no == str(row["staff_no"])
        ).first()

        if exists:
            skipped.append(
                f"Row {index + 2}: Staff No already exists"
            )
            continue

        employee = Employee(
            staff_no=str(row["staff_no"]),
            first_name=str(row["first_name"]),
            last_name=str(row["last_name"]),
            email=str(row["email"]),
            department=str(row["department"]),
            designation=str(row["designation"]),
            annual_salary=float(row["annual_salary"]),
            tax_id=str(row["tax_id"])
        )

        db.add(employee)

        imported += 1

    db.commit()

    return {
        "imported": imported,
        "skipped": skipped
    }
