from datetime import datetime

from pydantic import BaseModel


class EmployeeCompensationBase(BaseModel):

    employee_id: int

    basic_salary: float = 0

    housing_allowance: float = 0

    transport_allowance: float = 0

    meal_allowance: float = 0

    utility_allowance: float = 0

    responsibility_allowance: float = 0

    other_allowances: float = 0

    effective_from: datetime

    effective_to: datetime | None = None


class EmployeeCompensationCreate(
    EmployeeCompensationBase
):
    pass


class EmployeeCompensationResponse(
    EmployeeCompensationBase
):

    id: int

    is_active: bool

    created_at: datetime

    class Config:
        from_attributes = True