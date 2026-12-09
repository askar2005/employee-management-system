from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Response, status
from sqlalchemy.orm import Session

from app.dependencies.database import get_db
from app.schemas.department import DepartmentCreate, DepartmentRead, DepartmentUpdate
from app.services import department_service


router = APIRouter(prefix="/departments", tags=["departments"])
DatabaseSession = Annotated[Session, Depends(get_db)]


def _raise_http_error(exc: Exception) -> None:
    if isinstance(exc, department_service.DepartmentNotFoundError):
        raise HTTPException(status_code=404, detail="Department not found") from exc
    if isinstance(exc, department_service.DepartmentConflictError):
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    raise exc


@router.post("", response_model=DepartmentRead, status_code=status.HTTP_201_CREATED)
def create_department(payload: DepartmentCreate, db: DatabaseSession) -> DepartmentRead:
    try:
        return department_service.create_department(db, payload)
    except (department_service.DepartmentConflictError,) as exc:
        _raise_http_error(exc)


@router.get("", response_model=list[DepartmentRead])
def list_departments(db: DatabaseSession) -> list[DepartmentRead]:
    return department_service.list_departments(db)


@router.get("/{department_id}", response_model=DepartmentRead)
def get_department(
    department_id: Annotated[int, Path(gt=0)], db: DatabaseSession
) -> DepartmentRead:
    try:
        return department_service.get_department(db, department_id)
    except department_service.DepartmentNotFoundError as exc:
        _raise_http_error(exc)


@router.put("/{department_id}", response_model=DepartmentRead)
def update_department(
    department_id: Annotated[int, Path(gt=0)],
    payload: DepartmentUpdate,
    db: DatabaseSession,
) -> DepartmentRead:
    try:
        return department_service.update_department(db, department_id, payload)
    except (
        department_service.DepartmentNotFoundError,
        department_service.DepartmentConflictError,
    ) as exc:
        _raise_http_error(exc)


@router.delete("/{department_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_department(
    department_id: Annotated[int, Path(gt=0)], db: DatabaseSession
) -> Response:
    try:
        department_service.delete_department(db, department_id)
    except (
        department_service.DepartmentNotFoundError,
        department_service.DepartmentConflictError,
    ) as exc:
        _raise_http_error(exc)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
