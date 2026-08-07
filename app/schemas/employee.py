from pydantic import BaseModel, EmailStr


class EmployeeBase(BaseModel):
    staff_no: str
    first_name: str
    last_name: str
    email: EmailStr | None = None
    department: str | None = None
    designation: str | None = None
    annual_salary: float
    tax_id: str | None = None


class EmployeeCreate(EmployeeBase):
    pass


class EmployeeResponse(EmployeeBase):
    id: int

    class Config:
        from_attributes = True
        