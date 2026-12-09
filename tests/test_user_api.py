from datetime import date

import pytest
from fastapi.testclient import TestClient
from pwdlib import PasswordHash
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.dependencies.database import get_db
from app.main import app
from app.models import Department, Employee, EmployeeProject, Project, User


@pytest.fixture()
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, _record):
        dbapi_connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    app.state.test_session_factory = sessionmaker(engine)

    def override_get_db():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    del app.state.test_session_factory
    engine.dispose()


def _test_session():
    return app.state.test_session_factory()


def user_payload(**overrides):
    payload = {
        "name": "Ada Lovelace",
        "email": "ada@example.com",
        "password": "correct-horse-battery",
    }
    payload.update(overrides)
    return payload


def test_create_user_hashes_password_and_never_returns_hash(client):
    response = client.post("/users", json=user_payload())
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["name"] == "Ada Lovelace"
    assert body["role"] == "employee"
    assert body["is_active"] is True
    assert body["created_at"]
    assert "password_hash" not in body
    assert "password" not in body

    with _test_session() as db:
        stored_hash = db.get(User, body["id"]).password_hash
    assert stored_hash != "correct-horse-battery"
    assert PasswordHash.recommended().verify("correct-horse-battery", stored_hash)


def test_list_and_get_users_do_not_expose_password_hash(client):
    created = client.post("/users", json=user_payload())
    user_id = created.json()["id"]

    listed = client.get("/users")
    assert listed.status_code == 200
    assert len(listed.json()) == 1
    assert "password_hash" not in listed.json()[0]

    fetched = client.get(f"/users/{user_id}")
    assert fetched.status_code == 200
    assert fetched.json()["id"] == user_id
    assert "password_hash" not in fetched.json()


def test_update_user_details_and_password(client):
    created = client.post("/users", json=user_payload())
    user_id = created.json()["id"]
    updated = client.put(
        f"/users/{user_id}",
        json={"name": "Augusta Ada", "email": "augusta@example.com", "role": "manager", "is_active": False},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["name"] == "Augusta Ada"
    assert updated.json()["is_active"] is False
    assert "password_hash" not in updated.json()

    password_updated = client.put(
        f"/users/{user_id}", json={"password": "a-new-secure-password"}
    )
    assert password_updated.status_code == 200
    assert "password_hash" not in password_updated.json()
    with _test_session() as db:
        stored_hash = db.get(User, user_id).password_hash
    verifier = PasswordHash.recommended()
    assert verifier.verify("a-new-secure-password", stored_hash)
    assert not verifier.verify("correct-horse-battery", stored_hash)


def test_duplicate_email_and_update_conflict(client):
    assert client.post("/users", json=user_payload()).status_code == 201
    duplicate = client.post("/users", json=user_payload(name="Another User"))
    assert duplicate.status_code == 409
    second = client.post(
        "/users",
        json=user_payload(name="Grace Hopper", email="grace@example.com"),
    )
    assert second.status_code == 201
    conflict = client.put(
        f"/users/{second.json()['id']}", json={"email": "ada@example.com"}
    )
    assert conflict.status_code == 409


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "", "email": "ada@example.com", "password": "password123"},
        {"name": "Ada", "email": "not-an-email", "password": "password123"},
        {"name": "Ada", "email": "ada@example.com", "password": "short"},
        {"name": "Ada", "email": "ada@example.com", "password": "password123", "password_hash": "fake"},
        {"email": "ada@example.com", "password": "password123"},
    ],
)
def test_invalid_create_payload_returns_422(client, payload):
    assert client.post("/users", json=payload).status_code == 422


def test_invalid_update_and_missing_user(client):
    assert client.put("/users/1", json={}).status_code == 422
    assert client.put("/users/1", json={"email": "invalid"}).status_code == 422
    assert client.put("/users/1", json={"password_hash": "not-allowed"}).status_code == 422
    assert client.get("/users/0").status_code == 422
    assert client.get("/users/99").status_code == 404
    assert client.put("/users/99", json={"name": "Missing"}).status_code == 404
    assert client.delete("/users/99").status_code == 404


def test_delete_user_cascades_only_related_employee_and_assignments(client):
    created = client.post("/users", json=user_payload())
    user_id = created.json()["id"]
    with _test_session() as db:
        department = Department(department_name="Engineering")
        project = Project(project_name="Compiler")
        db.add_all([department, project])
        db.flush()
        employee = Employee(
            user_id=user_id,
            employee_code="EMP-1",
            first_name="Ada",
            last_name="Lovelace",
            email="ada.employee@example.com",
            department_id=department.id,
            designation="Engineer",
            joining_date=date(2024, 1, 1),
        )
        db.add(employee)
        db.flush()
        employee_id, project_id, department_id = employee.id, project.id, department.id
        db.add(EmployeeProject(employee_id=employee_id, project_id=project_id))
        db.commit()

    response = client.delete(f"/users/{user_id}")
    assert response.status_code == 204
    with _test_session() as db:
        assert db.get(User, user_id) is None
        assert db.get(Employee, employee_id) is None
        assert db.scalar(select(EmployeeProject).where(EmployeeProject.employee_id == employee_id)) is None
        assert db.get(Project, project_id) is not None
        assert db.get(Department, department_id) is not None


def test_delete_user_returns_no_content(client):
    created = client.post("/users", json=user_payload())
    assert client.delete(f"/users/{created.json()['id']}").status_code == 204

