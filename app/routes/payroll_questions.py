from fastapi import (
    APIRouter,
    Depends,
    Request,
    Form,
)

from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.core.dependencies import get_current_user

from app.models.user import User

from app.services.payroll_question_engine import (
    answer_payroll_question,
)


# ============================================================
# ROUTER
# ============================================================

router = APIRouter()


# ============================================================
# TEMPLATES
# ============================================================

templates = Jinja2Templates(
    directory="app/templates"
)


# ============================================================
# PAYROLL AI ASSISTANT PAGE
# ============================================================

@router.get("/reports/payroll/questions")
def payroll_questions(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    return templates.TemplateResponse(
        request=request,
        name="payroll_questions.html",
        context={
            "request": request,
            "active_page": "reports",
            "current_user": current_user,
            "question": "",
            "answer": None,
            "result": None,
        },
    )


# ============================================================
# ASK PAYROLL QUESTION
# ============================================================

@router.post("/reports/payroll/questions")
def ask_payroll_question(
    request: Request,

    # IMPORTANT:
    # The question comes from the HTML form body.
    question: str = Form(...),

    db: Session = Depends(get_db),

    current_user: User = Depends(
        get_current_user
    ),
):

    # --------------------------------------------------------
    # CLEAN QUESTION
    # --------------------------------------------------------

    question = (
        question or ""
    ).strip()

    # --------------------------------------------------------
    # SEND QUESTION TO ENGINE
    # --------------------------------------------------------

    result = answer_payroll_question(
        db=db,
        question=question,
    )

    # --------------------------------------------------------
    # RETURN PAGE
    # --------------------------------------------------------

    return templates.TemplateResponse(
        request=request,
        name="payroll_questions.html",
        context={
            "request": request,

            "active_page": "reports",

            "current_user": current_user,

            "question": question,

            "answer": result.get(
                "answer"
            ),

            "result": result,
        },
    )
