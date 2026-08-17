from fastapi import HTTPException

from app.database.connection import SessionLocal
from app.models.payroll import PayrollRun
from app.services.payroll_service import ensure_payroll_editable


db = SessionLocal()

try:

    payroll_run = (
        db.query(PayrollRun)
        .filter(
            PayrollRun.id == 2
        )
        .first()
    )

    if payroll_run is None:
        print("PAYROLL NOT FOUND")
    else:

        print(
            "PAYROLL:",
            payroll_run.id
        )

        print(
            "STATUS:",
            payroll_run.status
        )

        try:

            ensure_payroll_editable(
                payroll_run
            )

            print(
                "LOCK FAILED: "
                "processed payroll was considered editable."
            )

        except HTTPException as e:

            print(
                "LOCK WORKING:",
                e.detail
            )

finally:

    db.close()