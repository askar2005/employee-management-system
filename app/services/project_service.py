from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models import EmployeeProject, Project
from app.schemas.project import ProjectCreate, ProjectUpdate


class ProjectNotFoundError(Exception):
    pass


class ProjectConflictError(Exception):
    pass


def _project_query():
    return select(Project).options(
        selectinload(Project.employee_assignments).joinedload(EmployeeProject.employee)
    )


def _project_response(project: Project) -> dict:
    return {
        "id": project.id,
        "project_name": project.project_name,
        "description": project.description,
        "start_date": project.start_date,
        "end_date": project.end_date,
        "status": project.status,
        "employees": [assignment.employee for assignment in project.employee_assignments],
    }


def create_project(db: Session, payload: ProjectCreate) -> dict:
    project = Project(**payload.model_dump())
    db.add(project)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ProjectConflictError("A project with that name already exists") from exc
    project = db.scalar(_project_query().where(Project.id == project.id))
    return _project_response(project)


def list_projects(db: Session) -> list[dict]:
    return [_project_response(project) for project in db.scalars(_project_query().order_by(Project.id)).all()]


def get_project(db: Session, project_id: int) -> dict:
    project = db.scalar(_project_query().where(Project.id == project_id))
    if project is None:
        raise ProjectNotFoundError
    return _project_response(project)


def update_project(db: Session, project_id: int, payload: ProjectUpdate) -> dict:
    project = db.get(Project, project_id)
    if project is None:
        raise ProjectNotFoundError
    for field, value in payload.model_dump().items():
        setattr(project, field, value)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ProjectConflictError("A project with that name already exists") from exc
    return get_project(db, project_id)


def delete_project(db: Session, project_id: int) -> None:
    project = db.get(Project, project_id)
    if project is None:
        raise ProjectNotFoundError
    db.delete(project)
    db.commit()
