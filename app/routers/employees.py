from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Response, status
from sqlalchemy.orm import Session

from app.dependencies.database import get_db
from app.schemas.employee import EmployeeCreate, EmployeeRead, EmployeeUpdate
from app.schemas.project import ProjectSummary
from app.services import employee_project_service, employee_service


router = APIRouter(prefix="/employees", tags=["employees"])
DatabaseSession = Annotated[Session, Depends(get_db)]


def _map_error(exc: Exception) -> None:
    if isinstance(exc, employee_service.EmployeeNotFoundError):
        raise HTTPException(status_code=404, detail="Employee not found") from exc
    if isinstance(exc, employee_service.EmployeeReferenceError):
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if isinstance(exc, employee_service.EmployeeConflictError):
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    raise exc


@router.post("", response_model=EmployeeRead, status_code=status.HTTP_201_CREATED)
def create_employee(payload: EmployeeCreate, db: DatabaseSession) -> EmployeeRead:
    try:
        return employee_service.create_employee(db, payload)
    except employee_service.EmployeeReferenceError as exc:
        _map_error(exc)
    except employee_service.EmployeeConflictError as exc:
        _map_error(exc)


@router.get("", response_model=list[EmployeeRead])
def list_employees(db: DatabaseSession) -> list[EmployeeRead]:
    return employee_service.list_employees(db)


@router.get("/{employee_id}", response_model=EmployeeRead)
def get_employee(
    employee_id: Annotated[int, Path(gt=0)], db: DatabaseSession
) -> EmployeeRead:
    try:
        return employee_service.get_employee(db, employee_id)
    except employee_service.EmployeeNotFoundError as exc:
        _map_error(exc)


@router.put("/{employee_id}", response_model=EmployeeRead)
def update_employee(
    employee_id: Annotated[int, Path(gt=0)],
    payload: EmployeeUpdate,
    db: DatabaseSession,
) -> EmployeeRead:
    try:
        return employee_service.update_employee(db, employee_id, payload)
    except (
        employee_service.EmployeeNotFoundError,
        employee_service.EmployeeReferenceError,
        employee_service.EmployeeConflictError,
    ) as exc:
        _map_error(exc)


@router.delete("/{employee_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_employee(
    employee_id: Annotated[int, Path(gt=0)], db: DatabaseSession
) -> Response:
    try:
        employee_service.delete_employee(db, employee_id)
    except employee_service.EmployeeNotFoundError as exc:
        _map_error(exc)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{employee_id}/projects", response_model=list[ProjectSummary])
def list_employee_projects(
    employee_id: Annotated[int, Path(gt=0)], db: DatabaseSession
) -> list[ProjectSummary]:
    try:
        return employee_project_service.employee_projects(db, employee_id)
    except employee_project_service.AssignmentReferenceError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
