"""HTTP integration test for the basic tournament lifecycle.

Requires the project's normal runtime dependencies (including python-jose and passlib).
Authentication dependencies are overridden so this test focuses on tournament routes.
"""
import pytest

# The API imports its real JWT/password stack at module import time. Skip this
# HTTP suite if the runtime auth dependencies are absent in the test environment.
pytest.importorskip("jose")
pytest.importorskip("passlib")

from fastapi.testclient import TestClient

from app import models
from app.database import get_db
from app.dependencies import require_admin, require_judge, require_tournament_access
from app.main import app


@pytest.fixture()
def api_client(db_session):
    admin = models.User(
        id="test-admin-id", username="test-admin", password_hash="not-used", role="admin"
    )
    db_session.add(admin)
    db_session.commit()

    def override_db():
        yield db_session

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[require_admin] = lambda: admin
    app.dependency_overrides[require_judge] = lambda: admin
    app.dependency_overrides[require_tournament_access] = lambda: admin
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def test_http_tournament_cycle(api_client):
    response = api_client.post("/api/tournaments", json={
        "name": "Unicode Open ♟",
        "type": "swiss",
        "start_date": "2026-12-17",
        "location": "Zürich",
        "total_rounds": 1,
        "time_control": {"base_minutes": 10, "increment_seconds": 5},
    })
    assert response.status_code == 201, response.text
    tournament = response.json()
    tournament_id = tournament["id"]
    assert tournament["name"] == "Unicode Open ♟"

    for name, rating in [("Alice", 1800), ("Bob", 1700)]:
        response = api_client.post(f"/api/tournaments/{tournament_id}/players", json={
            "name": name, "rating": rating, "federation": "SUI",
        })
        assert response.status_code == 201, response.text

    response = api_client.post(f"/api/tournaments/{tournament_id}/start")
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "active"

    response = api_client.post(f"/api/tournaments/{tournament_id}/rounds/1/pairings")
    assert response.status_code == 200, response.text
    match = response.json()["rounds"][0]["matches"][0]

    response = api_client.put(
        f"/api/tournaments/{tournament_id}/matches/{match['id']}/result",
        json={"result": "1-0"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["result"] == "1-0"

    response = api_client.post(f"/api/tournaments/{tournament_id}/rounds/1/finish")
    assert response.status_code == 200, response.text
    assert response.json() == {"next_round": None, "tournament_finished": True}

    response = api_client.get(f"/api/tournaments/{tournament_id}")
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "finished"
    assert response.json()["rounds"][0]["matches"][0]["result"] == "1-0"
