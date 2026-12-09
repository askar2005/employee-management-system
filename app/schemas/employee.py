from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class DepartmentSummary(BaseModel):
    id: int
    department_name: str

    model_config = ConfigDict(from_attributes=True)


class EmployeeCreate(BaseModel):
    user_id: int = Field(gt=0)
    employee_code: str = Field(min_length=1, max_length=50)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    phone_number: str | None = Field(default=None, max_length=30)
    department_id: int = Field(gt=0)
    designation: str = Field(min_length=1, max_length=120)
    joining_date: date

    @field_validator("employee_code", "first_name", "last_name", "designation")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("field must not be blank")
        return value


class EmployeeUpdate(EmployeeCreate):
    pass


class EmployeeRead(BaseModel):
    id: int
    user_id: int
    employee_code: str
    first_name: str
    last_name: str
    email: EmailStr
    phone_number: str | None
    department_id: int
    department: DepartmentSummary
    designation: str
    joining_date: date
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class EmployeeSummary(BaseModel):
    id: int
    employee_code: str
    first_name: str
    last_name: str
    email: EmailStr
    designation: str

    model_config = ConfigDict(from_attributes=True)
