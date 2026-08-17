from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.connection import get_db

from app.services.payroll_service import (
    create_payroll_run,
    validate_payroll_run,
    approve_payroll,
    process_payroll,
)

from app.models.payroll import PayrollRun


router = APIRouter(
    prefix="/payroll",
    tags=["Payroll"]
)


# =====================================================
# CREATE PAYROLL RUN
# =====================================================

@router.post(
    "/runs",
    status_code=201
)
def create_payroll(
    year: int,
    month: int,
    db: Session = Depends(get_db)
):

    return create_payroll_run(
        db,
        year,
        month
    )


# =====================================================
# LIST PAYROLL RUNS
# =====================================================

@router.get(
    "/runs"
)
def list_payroll_runs(
    db: Session = Depends(get_db)
):

    return (
        db.query(PayrollRun)
        .order_by(
            PayrollRun.period_year.desc(),
            PayrollRun.period_month.desc()
        )
        .all()
    )


# =====================================================
# GET PAYROLL RUN
# =====================================================

@router.get(
    "/runs/{payroll_run_id}"
)
def get_payroll_run(
    payroll_run_id: int,
    db: Session = Depends(get_db)
):

    payroll_run = (
        db.query(PayrollRun)
        .filter(
            PayrollRun.id == payroll_run_id
        )
        .first()
    )

    if payroll_run is None:

        from fastapi import HTTPException

        raise HTTPException(
            status_code=404,
            detail="Payroll run not found."
        )

    return payroll_run


# =====================================================
# VALIDATE PAYROLL
# =====================================================

@router.get(
    "/runs/{payroll_run_id}/validate"
)
def validate_payroll(
    payroll_run_id: int,
    db: Session = Depends(get_db)
):

    return validate_payroll_run(
        db,
        payroll_run_id
    )


# =====================================================
# APPROVE PAYROLL
# =====================================================

@router.post(
    "/runs/{payroll_run_id}/approve"
)
def approve_payroll_run(
    payroll_run_id: int,
    approved_by: int,
    db: Session = Depends(get_db)
):

    return approve_payroll(
        db,
        payroll_run_id,
        approved_by
    )


# =====================================================
# PROCESS PAYROLL
# =====================================================

@router.post(
    "/runs/{payroll_run_id}/process"
)
def process_payroll_run(
    payroll_run_id: int,
    db: Session = Depends(get_db)
):

    return process_payroll(
        db,
        payroll_run_id
    )