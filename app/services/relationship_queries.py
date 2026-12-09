"""Reusable ORM queries with explicit loading plans for relationship views."""

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models import Department, Employee, EmployeeProject, Project


def employee_with_user(session: Session, employee_id: int) -> Employee | None:
    return session.scalar(
        select(Employee)
        .where(Employee.id == employee_id)
        .options(joinedload(Employee.user))
    )


def employee_with_department(session: Session, employee_id: int) -> Employee | None:
    return session.scalar(
        select(Employee)
        .where(Employee.id == employee_id)
        .options(joinedload(Employee.department))
    )


def employee_with_projects(session: Session, employee_id: int) -> Employee | None:
    return session.scalar(
        select(Employee)
        .where(Employee.id == employee_id)
        .options(
            selectinload(Employee.project_assignments).joinedload(EmployeeProject.project)
        )
    )


def department_with_employees(session: Session, department_id: int) -> Department | None:
    return session.scalar(
        select(Department)
        .where(Department.id == department_id)
        .options(selectinload(Department.employees))
    )


def project_with_employees(session: Session, project_id: int) -> Project | None:
    return session.scalar(
        select(Project)
        .where(Project.id == project_id)
        .options(
            selectinload(Project.employee_assignments)
            .joinedload(EmployeeProject.employee)
            .joinedload(Employee.user)
        )
    )
