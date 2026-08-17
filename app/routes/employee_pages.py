from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database.connection import get_db

from app.services.employee_service import get_all_employees
from app.services.dashboard_service import get_dashboard_summary

router = APIRouter()

templates = Jinja2Templates(directory="app/templates")


@router.get("/employees-page", response_class=HTMLResponse)
def employees_page(
    request: Request,
    db: Session = Depends(get_db)
):

    employees = get_all_employees(db)

    summary = get_dashboard_summary(db)

    return templates.TemplateResponse(
        request=request,
        name="employees.html",
        context={
            "request": request,
            "employees": employees,
            "summary": summary,
            "active_page": "employees"
        }
    )
