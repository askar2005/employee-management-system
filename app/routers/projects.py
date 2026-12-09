from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Response, status
from sqlalchemy.orm import Session

from app.dependencies.database import get_db
from app.schemas.employee import EmployeeSummary
from app.schemas.employee_project import EmployeeProjectRead
from app.schemas.project import ProjectCreate, ProjectRead, ProjectSummary, ProjectUpdate
from app.services import employee_project_service, project_service


router = APIRouter(prefix="/projects", tags=["projects"])
DatabaseSession = Annotated[Session, Depends(get_db)]


def _project_error(exc: Exception) -> None:
    if isinstance(exc, project_service.ProjectNotFoundError):
        raise HTTPException(status_code=404, detail="Project not found") from exc
    if isinstance(exc, project_service.ProjectConflictError):
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    raise exc


def _assignment_error(exc: Exception) -> None:
    if isinstance(exc, employee_project_service.AssignmentReferenceError):
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    if isinstance(exc, employee_project_service.AssignmentNotFoundError):
        raise HTTPException(status_code=404, detail="Assignment not found") from exc
    if isinstance(exc, employee_project_service.AssignmentConflictError):
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    raise exc


@router.post("", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
def create_project(payload: ProjectCreate, db: DatabaseSession) -> ProjectRead:
    try:
        return project_service.create_project(db, payload)
    except project_service.ProjectConflictError as exc:
        _project_error(exc)


@router.get("", response_model=list[ProjectRead])
def list_projects(db: DatabaseSession) -> list[ProjectRead]:
    return project_service.list_projects(db)


@router.get("/{project_id}", response_model=ProjectRead)
def get_project(project_id: Annotated[int, Path(gt=0)], db: DatabaseSession) -> ProjectRead:
    try:
        return project_service.get_project(db, project_id)
    except project_service.ProjectNotFoundError as exc:
        _project_error(exc)


@router.put("/{project_id}", response_model=ProjectRead)
def update_project(
    project_id: Annotated[int, Path(gt=0)], payload: ProjectUpdate, db: DatabaseSession
) -> ProjectRead:
    try:
        return project_service.update_project(db, project_id, payload)
    except (project_service.ProjectNotFoundError, project_service.ProjectConflictError) as exc:
        _project_error(exc)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: Annotated[int, Path(gt=0)], db: DatabaseSession) -> Response:
    try:
        project_service.delete_project(db, project_id)
    except project_service.ProjectNotFoundError as exc:
        _project_error(exc)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{project_id}/assign/{employee_id}",
    response_model=EmployeeProjectRead,
    status_code=status.HTTP_201_CREATED,
)
def assign_employee(
    project_id: Annotated[int, Path(gt=0)],
    employee_id: Annotated[int, Path(gt=0)],
    db: DatabaseSession,
) -> EmployeeProjectRead:
    try:
        return employee_project_service.assign_employee(db, project_id, employee_id)
    except employee_project_service.AssignmentReferenceError as exc:
        _assignment_error(exc)
    except employee_project_service.AssignmentConflictError as exc:
        _assignment_error(exc)


@router.get("/{project_id}/employees", response_model=list[EmployeeSummary])
def list_project_employees(
    project_id: Annotated[int, Path(gt=0)], db: DatabaseSession
) -> list[EmployeeSummary]:
    try:
        return employee_project_service.project_employees(db, project_id)
    except employee_project_service.AssignmentReferenceError as exc:
        _assignment_error(exc)


@router.delete(
    "/{project_id}/assign/{employee_id}", status_code=status.HTTP_204_NO_CONTENT
)
def remove_employee_assignment(
    project_id: Annotated[int, Path(gt=0)],
    employee_id: Annotated[int, Path(gt=0)],
    db: DatabaseSession,
) -> Response:
    try:
        employee_project_service.remove_assignment(db, project_id, employee_id)
    except (
        employee_project_service.AssignmentReferenceError,
        employee_project_service.AssignmentNotFoundError,
    ) as exc:
        _assignment_error(exc)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
