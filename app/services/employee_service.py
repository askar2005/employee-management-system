from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.models import Department, Employee, User
from app.schemas.employee import EmployeeCreate, EmployeeUpdate


class EmployeeNotFoundError(Exception):
    pass


class EmployeeReferenceError(Exception):
    pass


class EmployeeConflictError(Exception):
    pass


def _with_department(query):
    return query.options(joinedload(Employee.department))


def create_employee(db: Session, payload: EmployeeCreate) -> Employee:
    if db.get(User, payload.user_id) is None:
        raise EmployeeReferenceError("User does not exist")
    if db.get(Department, payload.department_id) is None:
        raise EmployeeReferenceError("Department does not exist")
    employee = Employee(**payload.model_dump())
    db.add(employee)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise EmployeeConflictError(
            "Employee code, email, or user profile is already in use"
        ) from exc
    return db.scalar(_with_department(select(Employee).where(Employee.id == employee.id)))


def list_employees(db: Session) -> list[Employee]:
    return list(db.scalars(_with_department(select(Employee).order_by(Employee.id))).all())


def get_employee(db: Session, employee_id: int) -> Employee:
    employee = db.scalar(_with_department(select(Employee).where(Employee.id == employee_id)))
    if employee is None:
        raise EmployeeNotFoundError
    return employee


def update_employee(db: Session, employee_id: int, payload: EmployeeUpdate) -> Employee:
    employee = db.get(Employee, employee_id)
    if employee is None:
        raise EmployeeNotFoundError
    if db.get(User, payload.user_id) is None:
        raise EmployeeReferenceError("User does not exist")
    if db.get(Department, payload.department_id) is None:
        raise EmployeeReferenceError("Department does not exist")
    for field, value in payload.model_dump().items():
        setattr(employee, field, value)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise EmployeeConflictError(
            "Employee code, email, or user profile is already in use"
        ) from exc
    return get_employee(db, employee_id)


def delete_employee(db: Session, employee_id: int) -> None:
    employee = db.get(Employee, employee_id)
    if employee is None:
        raise EmployeeNotFoundError
    db.delete(employee)
    db.commit()
