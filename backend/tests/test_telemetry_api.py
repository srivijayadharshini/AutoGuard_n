
from fastapi.testclient import TestClient

from app.core.dependencies import get_database
from app.main import app


def test_telemetry_post_returns_autonomous_workflow_results(
    db_session,
    monkeypatch
):
    def override_get_database():
        yield db_session

    monkeypatch.setitem(
        app.dependency_overrides,
        get_database,
        override_get_database
    )

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/telemetry/",
            json={
                "vehicle_id": 1,
                "source": "TELEMATICS",
                "engine_temperature": 118.0,
                "vibration_level": 2.5,
                "battery_voltage": 12.5,
                "engine_rpm": 2500.0,
                "recorded_at": "2026-12-04T12:00:00+05:30"
            }
        )

    assert response.status_code == 201, response.text

    data = response.json()

    assert data["vehicle_id"] == 1
    assert data["source"] == "telematics"
    assert data["engine_temperature"] == 118.0

    assert len(data["orchestration_results"]) == 1

    workflow = data["orchestration_results"][0]

    assert workflow["status"] == "awaiting_owner_action"
    assert workflow["current_step"] == "awaiting_owner_action"
    assert workflow["fault_event_id"] is not None
    assert workflow["workflow_execution_id"] is not None
