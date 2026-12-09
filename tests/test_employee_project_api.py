import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.dependencies.database import get_db
from app.main import app
from app.models import Department, User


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
    with Session(engine) as db:
        db.add_all(
            [
                Department(department_name="Engineering"),
                User(name="Ada User", email="ada@example.com", password_hash="testhash"),
                User(name="Grace User", email="grace@example.com", password_hash="testhash"),
            ]
        )
        db.commit()

    def override_get_db():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    engine.dispose()


def employee_payload(**overrides):
    payload = {
        "user_id": 1,
        "employee_code": "EMP-001",
        "first_name": "Ada",
        "last_name": "Lovelace",
        "email": "ada.employee@example.com",
        "phone_number": "555-0100",
        "department_id": 1,
        "designation": "Engineer",
        "joining_date": "2024-01-15",
    }
    payload.update(overrides)
    return payload


def project_payload(**overrides):
    payload = {
        "project_name": "Compiler",
        "description": "Build a compiler",
        "start_date": "2025-01-01",
        "end_date": "2025-12-31",
        "status": "planned",
    }
    payload.update(overrides)
    return payload


def create_employee(client, payload=None):
    response = client.post("/employees", json=payload or employee_payload())
    assert response.status_code == 201, response.text
    return response.json()


def create_project(client, payload=None):
    response = client.post("/projects", json=payload or project_payload())
    assert response.status_code == 201, response.text
    return response.json()


def test_employee_crud_and_department_data(client):
    created = client.post("/employees", json=employee_payload())
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["department"]["department_name"] == "Engineering"
    employee_id = body["id"]

    listed = client.get("/employees")
    assert listed.status_code == 200
    assert len(listed.json()) == 1
    assert client.get(f"/employees/{employee_id}").json()["id"] == employee_id

    updated = client.put(
        f"/employees/{employee_id}",
        json=employee_payload(
            employee_code="EMP-001", first_name="Augusta", email="augusta@example.com"
        ),
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["first_name"] == "Augusta"

    assert client.delete(f"/employees/{employee_id}").status_code == 204
    assert client.get(f"/employees/{employee_id}").status_code == 404


@pytest.mark.parametrize(
    "overrides",
    [
        {"employee_code": "EMP-001", "email": "duplicate@example.com", "user_id": 2},
        {"employee_code": "EMP-002", "email": "ada.employee@example.com", "user_id": 2},
        {"employee_code": "EMP-002", "email": "second@example.com", "user_id": 1},
    ],
)
def test_employee_unique_values_conflict(client, overrides):
    create_employee(client)
    response = client.post("/employees", json=employee_payload(**overrides))
    assert response.status_code == 409


@pytest.mark.parametrize("overrides", [{"user_id": 999}, {"department_id": 999}])
def test_employee_invalid_references_return_422(client, overrides):
    response = client.post("/employees", json=employee_payload(**overrides))
    assert response.status_code == 422


def test_employee_invalid_payload_and_missing_record(client):
    assert client.post("/employees", json={}).status_code == 422
    assert client.post("/employees", json=employee_payload(email="invalid-email")).status_code == 422
    assert client.get("/employees/999").status_code == 404
    assert client.put("/employees/999", json=employee_payload()).status_code == 404
    assert client.delete("/employees/999").status_code == 404
    assert client.get("/employees/0").status_code == 422


def test_project_crud_and_assigned_employee_detail(client):
    employee = create_employee(client)
    created = client.post("/projects", json=project_payload())
    assert created.status_code == 201, created.text
    project = created.json()
    project_id = project["id"]
    assert project["employees"] == []

    listed = client.get("/projects")
    assert listed.status_code == 200
    assert len(listed.json()) == 1
    assert client.get(f"/projects/{project_id}").json()["id"] == project_id

    assert client.post(f"/projects/{project_id}/assign/{employee['id']}").status_code == 201
    detail = client.get(f"/projects/{project_id}")
    assert detail.status_code == 200
    assert detail.json()["employees"][0]["id"] == employee["id"]

    updated = client.put(
        f"/projects/{project_id}",
        json=project_payload(project_name="Compiler v2", status="active"),
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["status"] == "active"

    assert client.delete(f"/projects/{project_id}").status_code == 204
    assert client.get(f"/projects/{project_id}").status_code == 404


@pytest.mark.parametrize(
    "payload",
    [
        {"project_name": "Backwards", "start_date": "2025-12-31", "end_date": "2025-01-01"},
        {"project_name": "Unknown status", "status": "deployed"},
        {},
    ],
)
def test_project_validation(client, payload):
    assert client.post("/projects", json=payload).status_code == 422


def test_project_invalid_id_and_missing_record(client):
    assert client.get("/projects/0").status_code == 422
    assert client.get("/projects/999").status_code == 404
    assert client.put("/projects/999", json=project_payload()).status_code == 404
    assert client.delete("/projects/999").status_code == 404


def test_duplicate_project_name_returns_conflict(client):
    create_project(client)
    response = client.post("/projects", json=project_payload())
    assert response.status_code == 409


def test_assignment_lists_duplicate_and_removal_preserves_entities(client):
    employee = create_employee(client)
    project = create_project(client)
    project_id, employee_id = project["id"], employee["id"]

    assigned = client.post(f"/projects/{project_id}/assign/{employee_id}")
    assert assigned.status_code == 201, assigned.text
    assert assigned.json()["employee_id"] == employee_id
    assert client.post(f"/projects/{project_id}/assign/{employee_id}").status_code == 409

    project_employees = client.get(f"/projects/{project_id}/employees")
    assert project_employees.status_code == 200
    assert [item["id"] for item in project_employees.json()] == [employee_id]
    employee_projects = client.get(f"/employees/{employee_id}/projects")
    assert employee_projects.status_code == 200
    assert [item["id"] for item in employee_projects.json()] == [project_id]

    assert client.delete(f"/projects/{project_id}/assign/{employee_id}").status_code == 204
    assert client.get(f"/employees/{employee_id}/projects").json() == []
    assert client.get(f"/projects/{project_id}/employees").json() == []
    assert client.get(f"/employees/{employee_id}").status_code == 200
    assert client.get(f"/projects/{project_id}").status_code == 200


def test_assignment_rejects_missing_entities(client):
    employee = create_employee(client)
    project = create_project(client)
    assert client.post(f"/projects/999/assign/{employee['id']}").status_code == 404
    assert client.post(f"/projects/{project['id']}/assign/999").status_code == 404


def test_assignment_requires_positive_path_ids(client):
    assert client.post("/projects/0/assign/1").status_code == 422
    assert client.post("/projects/1/assign/0").status_code == 422

