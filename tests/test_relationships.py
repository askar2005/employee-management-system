from datetime import date

import pytest
from sqlalchemy import create_engine, event, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, configure_mappers, joinedload, selectinload
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import Department, Employee, EmployeeProject, Project, User
from app.services.relationship_queries import (
    department_with_employees,
    employee_with_department,
    employee_with_projects,
    employee_with_user,
    project_with_employees,
)


@pytest.fixture()
def session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, _record):
        dbapi_connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    with Session(engine) as db:
        yield db
        db.rollback()
    engine.dispose()


@pytest.fixture()
def data(session):
    department = Department(department_name="Engineering")
    users = [
        User(name=f"User {i}", email=f"u{i}@example.test", password_hash="hash")
        for i in range(2)
    ]
    projects = [Project(project_name=f"Project {i}") for i in range(2)]
    session.add_all([department, *users, *projects])
    session.flush()
    employees = [
        Employee(
            user_id=user.id,
            employee_code=f"E{i}",
            first_name=f"First{i}",
            last_name="Test",
            email=f"e{i}@example.test",
            department_id=department.id,
            designation="Engineer",
            joining_date=date(2024, 1, 1),
        )
        for i, user in enumerate(users)
    ]
    session.add_all(employees)
    session.flush()
    session.add_all(
        [
            EmployeeProject(employee_id=employees[0].id, project_id=p.id)
            for p in projects
        ]
        + [EmployeeProject(employee_id=employees[1].id, project_id=projects[0].id)]
    )
    session.commit()
    return department, users, employees, projects


def test_relationships_and_assignment_cardinality(session, data):
    department, users, employees, projects = data
    configure_mappers()

    assert users[0].employee.id == employees[0].id
    assert employees[0].department.id == department.id
    assert len(employees[0].project_assignments) == 2
    assert len(projects[0].employee_assignments) == 2


@pytest.mark.parametrize(
    "factory,kwargs",
    [
        (lambda s, d, u, e, p: Employee(user_id=u[0].id, employee_code="OTHER", first_name="A", last_name="B", email="other@example.test", department_id=d.id, designation="Engineer", joining_date=date.today()), "user"),
        (lambda s, d, u, e, p: Employee(user_id=u[0].id, employee_code="E0", first_name="A", last_name="B", email="other@example.test", department_id=d.id, designation="Engineer", joining_date=date.today()), "employee_code"),
        (lambda s, d, u, e, p: Employee(user_id=u[0].id, employee_code="OTHER", first_name="A", last_name="B", email="e0@example.test", department_id=d.id, designation="Engineer", joining_date=date.today()), "email"),
    ],
)
def test_employee_uniqueness_constraints(session, data, factory, kwargs):
    department, users, employees, projects = data
    session.add(factory(session, department, users, employees, projects))
    with pytest.raises(IntegrityError):
        session.flush()
    session.rollback()


def test_invalid_foreign_keys_rejected(session, data):
    department, users, employees, projects = data
    session.add(Employee(user_id=9999, employee_code="BADUSER", first_name="A", last_name="B", email="baduser@example.test", department_id=department.id, designation="Engineer", joining_date=date.today()))
    with pytest.raises(IntegrityError):
        session.flush()
    session.rollback()
    session.add(Employee(user_id=users[0].id, employee_code="BADDEPT", first_name="A", last_name="B", email="baddept@example.test", department_id=9999, designation="Engineer", joining_date=date.today()))
    with pytest.raises(IntegrityError):
        session.flush()


def test_duplicate_assignment_rejected(session, data):
    _, _, employees, projects = data
    session.add(EmployeeProject(employee_id=employees[0].id, project_id=projects[0].id))
    with pytest.raises(IntegrityError):
        session.flush()


def test_delete_employee_and_project_cascade_assignments(session, data):
    _, _, employees, projects = data
    session.delete(employees[0])
    session.flush()
    assert session.scalar(select(EmployeeProject).where(EmployeeProject.employee_id == employees[0].id)) is None
    session.delete(projects[1])
    session.flush()
    assert session.scalar(select(EmployeeProject).where(EmployeeProject.project_id == projects[1].id)) is None


def test_delete_user_cascades_employee(session, data):
    _, users, employees, _ = data
    employee_id = employees[0].id
    session.delete(users[0])
    session.flush()
    assert session.get(Employee, employee_id) is None


def test_department_delete_is_restricted(session, data):
    department, _, _, _ = data
    session.delete(department)
    with pytest.raises(IntegrityError):
        session.flush()


def test_lazy_and_eager_relationship_loading(session, data):
    department, _, employees, projects = data
    employee_id, department_id, project_id = employees[0].id, department.id, projects[0].id
    session.expunge_all()

    lazy_employee = session.get(Employee, employee_id)
    assert lazy_employee.user.name == "User 0"
    assert lazy_employee.department.department_name == "Engineering"
    assert len(lazy_employee.project_assignments) == 2

    assert employee_with_user(session, employee_id).user.name == "User 0"
    assert employee_with_department(session, employee_id).department.department_name == "Engineering"
    assert len(employee_with_projects(session, employee_id).project_assignments) == 2
    assert len(department_with_employees(session, department_id).employees) == 2
    assert len(project_with_employees(session, project_id).employee_assignments) == 2


def test_loading_helpers_avoid_collection_n_plus_one(session, data):
    department, _, employees, _ = data
    department_id = department.id
    session.expunge_all()
    statements = []

    @event.listens_for(session.bind, "before_cursor_execute")
    def collect(_conn, _cursor, statement, _params, _context, _many):
        if statement.lstrip().lower().startswith("select"):
            statements.append(statement)

    result = session.scalars(
        select(Department)
        .where(Department.id == department_id)
        .options(selectinload(Department.employees).joinedload(Employee.user))
    ).all()
    assert len(result[0].employees) == len(employees)
    assert all(employee.user.name for employee in result[0].employees)
    assert len(statements) == 2

    session.expunge_all()
    statements.clear()
    employees_loaded = session.scalars(
        select(Employee).options(joinedload(Employee.user), joinedload(Employee.department))
    ).all()
    assert all(employee.user and employee.department for employee in employees_loaded)
    assert len(statements) == 1
