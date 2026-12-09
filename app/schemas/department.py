from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class DepartmentCreate(BaseModel):
    department_name: str = Field(min_length=1, max_length=150)
    description: str | None = None

    @field_validator("department_name")
    @classmethod
    def normalize_department_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("department_name must not be blank")
        return value


class DepartmentUpdate(DepartmentCreate):
    pass


class DepartmentRead(BaseModel):
    id: int
    department_name: str
    description: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
