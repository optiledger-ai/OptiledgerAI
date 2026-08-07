from fastapi import FastAPI

from fastapi import Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.routes.employee_import import router as employee_import_router
from app.routes.template_download import router as template_router

from app.routes.auth import router as auth_router
from app.routes.employee import router as employee_router
from fastapi.staticfiles import StaticFiles
from app.routes.employee_pages import router as employee_page_router

app = FastAPI(
    title="OptiLedger AI",
    version="1.0.0",
    debug=True
)

templates = Jinja2Templates(directory="app/templates")

@app.get("/")
def home():
    return {
        "message": "Welcome to OptiLedger AI"
    }

app.mount("/static", StaticFiles(directory="app/static"), name="static")

app.include_router(auth_router)

app.include_router(employee_router)

app.include_router(employee_page_router)

app.include_router(employee_import_router)

app.include_router(template_router)

@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="login.html"
    )

@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "request": request,
            "active_page": "dashboard"
        }
    )