"""
Tests for task API endpoints.
"""
import pytest

import main


@pytest.fixture(autouse=True)
def empty_tasks():
    """Tasks live in a module-level list: reset it around each test."""
    main.tasks.clear()
    yield
    main.tasks.clear()


class TestTaskEndpoints:
    """Test suite for task-related endpoints."""

    def test_task_lifecycle(self, client):
        """Create, list, toggle twice, then delete a task."""
        assert client.get("/api/tasks").json() == []

        payload = {"title": "Check Q4 stock", "priority": "high", "dueDate": "2025-10-08"}
        response = client.post("/api/tasks", json=payload)
        assert response.status_code == 201
        task = response.json()
        assert task == {**payload, "id": task["id"], "status": "pending"}

        assert client.get("/api/tasks").json() == [task]

        assert client.patch(f"/api/tasks/{task['id']}").json()["status"] == "completed"
        assert client.patch(f"/api/tasks/{task['id']}").json()["status"] == "pending"

        assert client.delete(f"/api/tasks/{task['id']}").status_code == 200
        assert client.get("/api/tasks").json() == []

    def test_newest_task_first(self, client):
        """New tasks are listed before older ones, as the client expects."""
        for title in ("first", "second"):
            client.post("/api/tasks", json={"title": title, "priority": "low", "dueDate": "2025-10-08"})
        assert [t["title"] for t in client.get("/api/tasks").json()] == ["second", "first"]

    @pytest.mark.parametrize("payload", [
        {"title": "", "priority": "high", "dueDate": "2025-10-08"},
        {"title": "x", "priority": "urgent", "dueDate": "2025-10-08"},
        {"title": "x", "priority": "high", "dueDate": "not-a-date"},
        {"title": "x", "priority": "high"},
    ])
    def test_create_task_invalid_payload(self, client, payload):
        """Invalid payloads are rejected with 422."""
        assert client.post("/api/tasks", json=payload).status_code == 422

    @pytest.mark.parametrize("method", ["patch", "delete"])
    def test_unknown_task_returns_404(self, client, method):
        """Toggling or deleting an unknown task returns 404."""
        assert getattr(client, method)("/api/tasks/nope").status_code == 404
