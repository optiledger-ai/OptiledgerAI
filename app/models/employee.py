from sqlalchemy import Column, Integer, String, Float

from app.database.connection import Base


class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)

    staff_no = Column(String, unique=True, nullable=False)

    first_name = Column(String, nullable=False)

    last_name = Column(String, nullable=False)

    email = Column(String, unique=True)

    department = Column(String)

    designation = Column(String)

    annual_salary = Column(Float)

    tax_id = Column(String)
    