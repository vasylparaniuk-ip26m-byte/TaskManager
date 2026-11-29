
import pytest

from app import create_app


@pytest.fixture()
def client(tmp_path):
    db_path = tmp_path / "test_tasks.sqlite3"

    app = create_app({
        "TESTING": True,
        "DATABASE": str(db_path)
    })

    with app.test_client() as client:
        yield client


def test_get_empty_tasks(client):
    response = client.get("/tasks")

    assert response.status_code == 200
    assert response.get_json() == []


def test_create_task(client):
    response = client.post(
        "/tasks",
        json={
            "title": "Test task",
            "description": "Test description"
        }
    )

    assert response.status_code == 201
    assert response.get_json()["title"] == "Test task"
    assert response.get_json()["completed"] == 0


def test_get_task(client):
    created = client.post(
        "/tasks",
        json={"title": "Test task"}
    )

    task_id = created.get_json()["id"]

    response = client.get(f"/tasks/{task_id}")

    assert response.status_code == 200
    assert response.get_json()["title"] == "Test task"


def test_update_task(client):
    created = client.post(
        "/tasks",
        json={"title": "Old title"}
    )

    task_id = created.get_json()["id"]

    response = client.put(
        f"/tasks/{task_id}",
        json={
            "title": "New title",
            "completed": True
        }
    )

    assert response.status_code == 200
    assert response.get_json()["title"] == "New title"
    assert response.get_json()["completed"] == 1


def test_delete_task(client):
    created = client.post(
        "/tasks",
        json={"title": "Task to delete"}
    )

    task_id = created.get_json()["id"]

    response = client.delete(f"/tasks/{task_id}")

    assert response.status_code == 204

    check = client.get(f"/tasks/{task_id}")
    assert check.status_code == 404


def test_get_nonexistent_task(client):
    response = client.get("/tasks/999")

    assert response.status_code == 404


def test_create_task_without_title(client):
    response = client.post(
        "/tasks",
        json={"description": "Missing title"}
    )

    assert response.status_code == 400


def test_create_task_with_invalid_json(client):
    response = client.post(
        "/tasks",
        data="invalid json",
        content_type="application/json"
    )

    assert response.status_code == 400


def test_update_task_with_invalid_completed(client):
    created = client.post(
        "/tasks",
        json={"title": "Test task"}
    )

    task_id = created.get_json()["id"]

    response = client.put(
        f"/tasks/{task_id}",
        json={"completed": "yes"}
    )

    assert response.status_code == 400


def test_sql_injection_protection(client):
    malicious_title = "'; DROP TABLE tasks; --"

    response = client.post(
        "/tasks",
        json={"title": malicious_title}
    )

    assert response.status_code == 201

    check = client.get("/tasks")

    assert check.status_code == 200
    assert len(check.get_json()) == 1
    assert check.get_json()[0]["title"] == malicious_title
