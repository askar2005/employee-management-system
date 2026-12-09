from datetime import datetime

from pydantic import BaseModel, ConfigDict


class EmployeeProjectRead(BaseModel):
    id: int
    employee_id: int
    project_id: int
    assigned_at: datetime

    model_config = ConfigDict(from_attributes=True)
