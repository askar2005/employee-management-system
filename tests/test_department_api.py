import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.dependencies.database import get_db
from app.main import app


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

    def override_get_db():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    engine.dispose()


def test_department_crud_flow(client):
    created = client.post(
        "/departments",
        json={"department_name": "  Engineering  ", "description": "Platform team"},
    )
    assert created.status_code == 201
    department = created.json()
    assert department["department_name"] == "Engineering"
    assert department["description"] == "Platform team"
    department_id = department["id"]
    assert department["created_at"]

    listed = client.get("/departments")
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    fetched = client.get(f"/departments/{department_id}")
    assert fetched.status_code == 200
    assert fetched.json()["id"] == department_id

    updated = client.put(
        f"/departments/{department_id}",
        json={"department_name": "Research", "description": None},
    )
    assert updated.status_code == 200
    assert updated.json()["department_name"] == "Research"
    assert updated.json()["description"] is None

    deleted = client.delete(f"/departments/{department_id}")
    assert deleted.status_code == 204
    assert client.get(f"/departments/{department_id}").status_code == 404


def test_duplicate_department_name_returns_conflict(client):
    payload = {"department_name": "Engineering"}
    assert client.post("/departments", json=payload).status_code == 201
    response = client.post("/departments", json=payload)
    assert response.status_code == 409


@pytest.mark.parametrize("department_id", [0, -1, "not-an-id"])
def test_invalid_department_id_returns_validation_error(client, department_id):
    assert client.get(f"/departments/{department_id}").status_code == 422


@pytest.mark.parametrize(
    "method,path,payload",
    [
        ("post", "/departments", {}),
        ("post", "/departments", {"department_name": "   "}),
        ("post", "/departments", {"department_name": "x" * 151}),
        ("put", "/departments/1", {"description": "missing name"}),
        ("put", "/departments/1", {"department_name": "   "}),
    ],
)
def test_invalid_request_payload_returns_422(client, method, path, payload):
    response = getattr(client, method)(path, json=payload)
    assert response.status_code == 422


def test_missing_department_update_and_delete_return_404(client):
    payload = {"department_name": "Research", "description": None}
    assert client.get("/departments/50").status_code == 404
    assert client.put("/departments/50", json=payload).status_code == 404
    assert client.delete("/departments/50").status_code == 404
