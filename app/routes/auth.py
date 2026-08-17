
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
    Form,
)
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.schemas.user import UserCreate, UserResponse, UserLogin
from app.services.user_service import (
    create_user,
    authenticate_user,
)
from app.core.auth import create_access_token


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)

templates = Jinja2Templates(
    directory="app/templates"
)


# ============================================================
# BROWSER REGISTRATION PAGE
# ============================================================

@router.get(
    "/register",
    response_class=HTMLResponse
)
def register_page(
    request: Request
):
    return templates.TemplateResponse(
        request=request,
        name="register.html",
        context={
            "request": request
        }
    )


# ============================================================
# BROWSER REGISTRATION
# ============================================================

@router.post(
    "/register"
)
def register_from_browser(
    request: Request,
    full_name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    full_name = full_name.strip()
    email = email.strip().lower()

    if not full_name:
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={
                "request": request,
                "error": "Full name is required.",
                "full_name": full_name,
                "email": email
            },
            status_code=400
        )

    if not email:
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={
                "request": request,
                "error": "Email address is required.",
                "full_name": full_name,
                "email": email
            },
            status_code=400
        )

    if len(password) < 6:
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={
                "request": request,
                "error": "Password must contain at least 6 characters.",
                "full_name": full_name,
                "email": email
            },
            status_code=400
        )

    user = UserCreate(
        full_name=full_name,
        email=email,
        password=password
    )

    db_user = create_user(
        db,
        user
    )

    if db_user is None:
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={
                "request": request,
                "error": "An account with this email address already exists.",
                "full_name": full_name,
                "email": email
            },
            status_code=400
        )

    return RedirectResponse(
        url="/login?registered=success",
        status_code=303
    )


# ============================================================
# API REGISTRATION
# ============================================================

@router.post(
    "/register/api",
    response_model=UserResponse
)
def register_user(
    user: UserCreate,
    db: Session = Depends(get_db)
):
    db_user = create_user(
        db,
        user
    )

    if db_user is None:
        raise HTTPException(
            status_code=400,
            detail="Email already registered."
        )

    return db_user


# ============================================================
# BROWSER LOGIN
# ============================================================

@router.post(
    "/login/browser"
)
def browser_login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    email = email.strip().lower()

    user = authenticate_user(
        db,
        email,
        password
    )

    if user is None:
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={
                "request": request,
                "error": "Invalid email or password.",
                "email": email
            },
            status_code=401
        )

    token = create_access_token(
        {
            "sub": user.email
        }
    )

    response = RedirectResponse(
        url="/dashboard",
        status_code=303
    )

    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=30 * 60
    )

    return response


# ============================================================
# API LOGIN
# ============================================================

@router.post(
    "/login"
)
def login(
    credentials: UserLogin,
    db: Session = Depends(get_db)
):
    user = authenticate_user(
        db,
        credentials.email,
        credentials.password
    )

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password."
        )

    token = create_access_token(
        {
            "sub": user.email
        }
    )

    return {
        "access_token": token,
        "token_type": "bearer"
    }

