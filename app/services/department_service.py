from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Department
from app.schemas.department import DepartmentCreate, DepartmentUpdate


class DepartmentNotFoundError(Exception):
    pass


class DepartmentConflictError(Exception):
    pass


def create_department(db: Session, payload: DepartmentCreate) -> Department:
    department = Department(**payload.model_dump())
    db.add(department)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise DepartmentConflictError("A department with that name already exists") from exc
    db.refresh(department)
    return department


def list_departments(db: Session) -> list[Department]:
    return list(db.scalars(select(Department).order_by(Department.id)).all())


def get_department(db: Session, department_id: int) -> Department:
    department = db.get(Department, department_id)
    if department is None:
        raise DepartmentNotFoundError
    return department


def update_department(
    db: Session, department_id: int, payload: DepartmentUpdate
) -> Department:
    department = get_department(db, department_id)
    for field, value in payload.model_dump().items():
        setattr(department, field, value)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise DepartmentConflictError("A department with that name already exists") from exc
    db.refresh(department)
    return department


def delete_department(db: Session, department_id: int) -> None:
    department = get_department(db, department_id)
    db.delete(department)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise DepartmentConflictError(
            "Department cannot be deleted while employees are assigned to it"
        ) from exc
