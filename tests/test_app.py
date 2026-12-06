import pytest

from app import create_app


@pytest.fixture()
def client():
    """Provide an isolated Flask test client for each test case."""
    app = create_app(
        {
            "TESTING": True,
            "APP_VERSION": "2.0.0-test",
            "APP_ENV": "testing",
            "BUILD_NUMBER": "42",
        }
    )
    with app.test_client() as test_client:
        yield test_client


def test_index_page_returns_200_and_title(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"TaskFlow" in response.data


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.get_json()
    assert data == {
        "status": "ok",
        "service": "flask-cicd-app",
        "version": "2.0.0-test",
        "environment": "testing",
    }


def test_info_endpoint(client):
    response = client.get("/api/info")
    assert response.status_code == 200
    data = response.get_json()
    assert data == {
        "app": "TaskFlow CI/CD",
        "version": "2.0.0-test",
        "environment": "testing",
        "build": "42",
    }


def test_get_tasks_initially_empty(client):
    response = client.get("/api/tasks")
    assert response.status_code == 200
    data = response.get_json()
    assert data == {"tasks": [], "count": 0}


def test_create_task_success(client):
    response = client.post("/api/tasks", json={"title": "Configurer Jenkins"})
    assert response.status_code == 201
    created = response.get_json()
    assert created["id"] == 1
    assert created["title"] == "Configurer Jenkins"
    assert created["done"] is False

    list_response = client.get("/api/tasks")
    assert list_response.status_code == 200
    list_data = list_response.get_json()
    assert list_data["count"] == 1
    assert list_data["tasks"][0]["title"] == "Configurer Jenkins"


def test_create_task_validation_errors(client):
    # Empty title
    res_empty = client.post("/api/tasks", json={"title": ""})
    assert res_empty.status_code == 400
    assert "error" in res_empty.get_json()

    # Whitespace-only title
    res_spaces = client.post("/api/tasks", json={"title": "   "})
    assert res_spaces.status_code == 400
    assert "error" in res_spaces.get_json()

    # Missing title key
    res_missing = client.post("/api/tasks", json={})
    assert res_missing.status_code == 400
    assert "error" in res_missing.get_json()

    # Non-JSON payload
    res_non_json = client.post("/api/tasks", data="not json", content_type="text/plain")
    assert res_non_json.status_code == 400
    assert "error" in res_non_json.get_json()


def test_toggle_task_success_and_not_found(client):
    create_res = client.post("/api/tasks", json={"title": "Tester Docker"})
    task_id = create_res.get_json()["id"]

    toggle_on = client.patch(f"/api/tasks/{task_id}/toggle")
    assert toggle_on.status_code == 200
    assert toggle_on.get_json()["done"] is True

    toggle_off = client.patch(f"/api/tasks/{task_id}/toggle")
    assert toggle_off.status_code == 200
    assert toggle_off.get_json()["done"] is False

    not_found = client.patch("/api/tasks/999/toggle")
    assert not_found.status_code == 404
    assert "error" in not_found.get_json()


def test_delete_task_success_and_not_found(client):
    create_res = client.post("/api/tasks", json={"title": "Publier sur Docker Hub"})
    task_id = create_res.get_json()["id"]

    delete_res = client.delete(f"/api/tasks/{task_id}")
    assert delete_res.status_code == 200
    assert delete_res.get_json() == {"deleted": task_id}

    list_res = client.get("/api/tasks")
    assert list_res.get_json()["count"] == 0

    not_found = client.delete("/api/tasks/999")
    assert not_found.status_code == 404
    assert "error" in not_found.get_json()
