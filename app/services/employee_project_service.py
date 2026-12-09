from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Employee, EmployeeProject, Project


class AssignmentNotFoundError(Exception):
    pass


class AssignmentReferenceError(Exception):
    pass


class AssignmentConflictError(Exception):
    pass


def assign_employee(db: Session, project_id: int, employee_id: int) -> EmployeeProject:
    project = db.get(Project, project_id)
    if project is None:
        raise AssignmentReferenceError("Project does not exist")
    employee = db.get(Employee, employee_id)
    if employee is None:
        raise AssignmentReferenceError("Employee does not exist")
    existing = db.scalar(
        select(EmployeeProject).where(
            EmployeeProject.project_id == project_id,
            EmployeeProject.employee_id == employee_id,
        )
    )
    if existing is not None:
        raise AssignmentConflictError("Employee is already assigned to this project")
    assignment = EmployeeProject(project_id=project_id, employee_id=employee_id)
    db.add(assignment)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise AssignmentConflictError("Employee is already assigned to this project") from exc
    db.refresh(assignment)
    return assignment


def project_employees(db: Session, project_id: int) -> list[Employee]:
    if db.get(Project, project_id) is None:
        raise AssignmentReferenceError("Project does not exist")
    return list(
        db.scalars(
            select(Employee)
            .join(EmployeeProject, EmployeeProject.employee_id == Employee.id)
            .where(EmployeeProject.project_id == project_id)
            .order_by(Employee.id)
        ).all()
    )


def employee_projects(db: Session, employee_id: int) -> list[Project]:
    if db.get(Employee, employee_id) is None:
        raise AssignmentReferenceError("Employee does not exist")
    return list(
        db.scalars(
            select(Project)
            .join(EmployeeProject, EmployeeProject.project_id == Project.id)
            .where(EmployeeProject.employee_id == employee_id)
            .order_by(Project.id)
        ).all()
    )


def remove_assignment(db: Session, project_id: int, employee_id: int) -> None:
    assignment = db.scalar(
        select(EmployeeProject).where(
            EmployeeProject.project_id == project_id,
            EmployeeProject.employee_id == employee_id,
        )
    )
    if assignment is None:
        if db.get(Project, project_id) is None:
            raise AssignmentReferenceError("Project does not exist")
        if db.get(Employee, employee_id) is None:
            raise AssignmentReferenceError("Employee does not exist")
        raise AssignmentNotFoundError
    db.delete(assignment)
    db.commit()
