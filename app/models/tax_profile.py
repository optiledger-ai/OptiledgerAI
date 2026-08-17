from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Boolean,
    DateTime,
    Date,
    ForeignKey,
    Text
)

from sqlalchemy.sql import func

from app.database.connection import Base


class TaxProfile(Base):

    __tablename__ = "tax_profiles"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    employee_id = Column(
        Integer,
        ForeignKey("employees.id"),
        nullable=False
    )

    # ===========================
    # Rent Information
    # ===========================

    annual_rent = Column(
        Float,
        default=0,
        nullable=False
    )

    landlord_name = Column(
        String
    )

    landlord_phone = Column(
        String
    )

    landlord_email = Column(
        String
    )

    landlord_address = Column(
        Text
    )

    property_address = Column(
        Text
    )

    rent_payment_date = Column(
        Date
    )

    rent_payment_reference = Column(
        String
    )

    rent_document_path = Column(
        String
    )

    # ===========================
    # Other Tax Information
    # ===========================

    life_assurance_premium = Column(
        Float,
        default=0,
        nullable=False
    )

    mortgage_interest = Column(
        Float,
        default=0,
        nullable=False
    )

    other_tax_reliefs = Column(
        Float,
        default=0,
        nullable=False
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
    # Effective Date
    # ===========================

    effective_from = Column(
        Date,
        nullable=False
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
