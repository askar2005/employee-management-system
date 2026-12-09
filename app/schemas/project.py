from datetime import date

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.employee import EmployeeSummary


PROJECT_STATUSES = {"planned", "active", "on_hold", "completed", "cancelled"}


class ProjectCreate(BaseModel):
    project_name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    status: str = "planned"

    @field_validator("project_name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("project_name must not be blank")
        return value

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str) -> str:
        value = value.strip().lower()
        if value not in PROJECT_STATUSES:
            raise ValueError(f"status must be one of: {', '.join(sorted(PROJECT_STATUSES))}")
        return value

    @model_validator(mode="after")
    def validate_dates(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError("end_date must not be earlier than start_date")
        return self


class ProjectUpdate(ProjectCreate):
    pass


class ProjectRead(BaseModel):
    id: int
    project_name: str
    description: str | None
    start_date: date | None
    end_date: date | None
    status: str
    employees: list[EmployeeSummary] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class ProjectSummary(BaseModel):
    id: int
    project_name: str
    description: str | None
    start_date: date | None
    end_date: date | None
    status: str

    model_config = ConfigDict(from_attributes=True)
