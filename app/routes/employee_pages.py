from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.employee import Employee

router = APIRouter()

templates = Jinja2Templates(directory="app/templates")


@router.get("/employees-page", response_class=HTMLResponse)
def employees_page(
    request: Request,
    db: Session = Depends(get_db)
):

    employees = db.query(Employee).all()

    return templates.TemplateResponse(
        request=request,
        name="employees.html",
        context={
            "request": request,
            "employees": employees,
            "active_page": "employees",
            "test_message": "THIS IS THE NEW TEMPLATE"
        }
    )
