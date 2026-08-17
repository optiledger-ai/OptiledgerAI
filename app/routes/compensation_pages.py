from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.services.employee_service import get_all_employees
from app.services.compensation_service import get_active_compensation


router = APIRouter()

templates = Jinja2Templates(
    directory="app/templates"
)


@router.get(
    "/compensation-page",
    response_class=HTMLResponse
)
def compensation_page(
    request: Request,
    db: Session = Depends(get_db)
):

    employees = get_all_employees(db)

    compensation_data = []

    for employee in employees:

        compensation = get_active_compensation(
            db,
            employee.id
        )

        compensation_data.append({
            "employee": employee,
            "compensation": compensation
        })

    return templates.TemplateResponse(
        request=request,
        name="compensation.html",
        context={
            "request": request,
            "employees": employees,
            "compensation_data": compensation_data,
            "active_page": "compensation"
        }
    )
