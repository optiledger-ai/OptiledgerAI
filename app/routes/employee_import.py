from fastapi import APIRouter, UploadFile, File, Depends
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from urllib.parse import quote

from app.database.connection import get_db
from app.services.import_service import import_employees


router = APIRouter(
    prefix="/employee-import",
    tags=["Employee Import"]
)


@router.post("/")
async def upload_employee_excel(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):

    # Import employees
    result = import_employees(
        db,
        file
    )

    # Get import results
    imported = result["imported"]
    skipped = result["skipped"]

    # Correct singular/plural wording
    employee_word = (
        "employee"
        if imported == 1
        else "employees"
    )

    # Build success message
    message = (
        f"Import completed: "
        f"{imported} {employee_word} imported."
    )

    # Add skipped count
    if skipped:

        message += (
            f" {len(skipped)} row(s) skipped."
        )

    # Encode the message safely for the URL
    encoded_message = quote(
        message
    )

    # Encode skipped-row details
    skipped_details = quote(
        "||".join(skipped)
    )

    return RedirectResponse(
        url=(
            "/employees-page"
            f"?import_message={encoded_message}"
            f"&import_skipped={skipped_details}"
        ),
        status_code=303
    )
