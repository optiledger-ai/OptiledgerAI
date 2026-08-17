from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    Text
)

from sqlalchemy.sql import func

from app.database.connection import Base


class StatutoryContribution(Base):

    __tablename__ = "statutory_contributions"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    # ===========================
    # Payroll Linkage
    # ===========================

    payroll_run_id = Column(
        Integer,
        ForeignKey("payroll_runs.id"),
        nullable=False
    )

    payroll_item_id = Column(
        Integer,
        ForeignKey("payroll_items.id"),
        nullable=False
    )

    employee_id = Column(
        Integer,
        ForeignKey("employees.id"),
        nullable=False
    )

    # ===========================
    # Contribution Type
    # ===========================

    contribution_type = Column(
        String,
        nullable=False
    )

    # Expected values:
    # PENSION
    # NHF
    # NHIS

    # ===========================
    # Contribution Amounts
    # ===========================

    employee_amount = Column(
        Float,
        default=0,
        nullable=False
    )

    employer_amount = Column(
        Float,
        default=0,
        nullable=False
    )

    total_amount = Column(
        Float,
        default=0,
        nullable=False
    )

    # ===========================
    # Remittance
    # ===========================

    remittance_status = Column(
        String,
        default="Pending",
        nullable=False
    )

    remittance_date = Column(
        DateTime(timezone=True)
    )

    remitted_amount = Column(
        Float,
        default=0,
        nullable=False
    )

    remittance_reference = Column(
        String
    )

    # ===========================
    # Administrator / Authority
    # ===========================

    authority_name = Column(
        String
    )

    registration_reference = Column(
        String
    )

    # ===========================
    # Supporting Evidence
    # ===========================

    evidence_document_path = Column(
        String
    )

    evidence_notes = Column(
        Text
    )

    # ===========================
    # Verification
    # ===========================

    verification_status = Column(
        String,
        default="Pending",
        nullable=False
    )

    verified_by = Column(
        Integer,
        ForeignKey("users.id")
    )

    verified_at = Column(
        DateTime(timezone=True)
    )

    verification_notes = Column(
        Text
    )

    # ===========================
    # Audit Columns
    # ===========================

    is_active = Column(
        Boolean,
        default=True,
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )