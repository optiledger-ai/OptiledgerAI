from datetime import date

from pydantic import BaseModel, Field


class TaxProfileBase(BaseModel):

    employee_id: int

    annual_rent: float = Field(
        default=0,
        ge=0
    )

    life_assurance_premium: float = Field(
        default=0,
        ge=0
    )

    mortgage_interest: float = Field(
        default=0,
        ge=0
    )

    other_tax_reliefs: float = Field(
        default=0,
        ge=0
    )

    effective_from: date


class TaxProfileCreate(TaxProfileBase):
    pass


class TaxProfileUpdate(BaseModel):

    annual_rent: float = Field(
        default=0,
        ge=0
    )

    life_assurance_premium: float = Field(
        default=0,
        ge=0
    )

    mortgage_interest: float = Field(
        default=0,
        ge=0
    )

    other_tax_reliefs: float = Field(
        default=0,
        ge=0
    )

    effective_from: date


class TaxProfileResponse(TaxProfileBase):

    id: int

    class Config:
        from_attributes = True