from fastapi import APIRouter, UploadFile, File, Depends
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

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
    import_employees(db, file)

    # Redirect back to Employees page
    return RedirectResponse(
        url="/employees-page",
        status_code=303
    )
