from fastapi import APIRouter
from fastapi.responses import FileResponse
import pandas as pd
import os

router = APIRouter(
    prefix="/templates",
    tags=["Templates"]
)


@router.get("/employee-template")
def download_employee_template():

    columns = [
        "staff_no",
        "first_name",
        "last_name",
        "email",
        "department",
        "designation",
        "annual_salary",
        "tax_id"
    ]

    df = pd.DataFrame(columns=columns)

    os.makedirs("app/static/templates", exist_ok=True)

    filename = "app/static/templates/employee_template.xlsx"

    df.to_excel(filename, index=False)

    return FileResponse(
        filename,
        filename="employee_template.xlsx"
    )
