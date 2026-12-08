
import asyncio
from unittest.mock import Mock

import pytest

from app.services.notification_worker import NotificationWorker


def test_process_cycle_recovers_and_processes_notifications(
    monkeypatch
):
    db = Mock()

    monkeypatch.setattr(
        "app.services.notification_worker.SessionLocal",
        lambda: db
    )

    monkeypatch.setattr(
        "app.services.notification_worker."
        "NotificationRepository.recover_stale_claims",
        lambda db, timeout_minutes: 2
    )

    expected_results = [
        {"processed": True, "notification_id": 1, "status": "sent"},
        {"processed": True, "notification_id": 2, "status": "sent"},
    ]

    monkeypatch.setattr(
        "app.services.notification_worker."
        "NotificationDeliveryService.process_batch",
        lambda db, limit: expected_results
    )

    worker = NotificationWorker(
        poll_interval_seconds=5,
        batch_size=10,
        stale_timeout_minutes=10
    )

    result = worker.process_cycle()

    assert result["recovered_count"] == 2
    assert result["processed_count"] == 2
    assert result["results"] == expected_results

    db.close.assert_called_once()


def test_process_cycle_closes_session_when_processing_fails(
    monkeypatch
):
    db = Mock()

    monkeypatch.setattr(
        "app.services.notification_worker.SessionLocal",
        lambda: db
    )

    def raise_error(db, timeout_minutes):
        raise RuntimeError("Recovery failed")

    monkeypatch.setattr(
        "app.services.notification_worker."
        "NotificationRepository.recover_stale_claims",
        raise_error
    )

    worker = NotificationWorker()

    with pytest.raises(RuntimeError, match="Recovery failed"):
        worker.process_cycle()

    db.close.assert_called_once()


def test_worker_stops_when_stop_event_is_set(monkeypatch):
    worker = NotificationWorker(poll_interval_seconds=1)

    async def run_test():
        stop_event = asyncio.Event()
        loop = asyncio.get_running_loop()
        cycle_calls = []

        def fake_process_cycle():
            cycle_calls.append(True)
            loop.call_soon_threadsafe(stop_event.set)

            return {
                "recovered_count": 0,
                "processed_count": 0,
                "results": []
            }

        monkeypatch.setattr(
            worker,
            "process_cycle",
            fake_process_cycle
        )

        await worker.run(stop_event)

        assert stop_event.is_set()
        assert len(cycle_calls) == 1

    asyncio.run(run_test())


@pytest.mark.parametrize(
    "kwargs",
    [
        {"poll_interval_seconds": 0},
        {"batch_size": 0},
        {"batch_size": 101},
        {"stale_timeout_minutes": 0},
    ]
)
def test_worker_rejects_invalid_configuration(kwargs):
    with pytest.raises(ValueError):
        NotificationWorker(**kwargs)




def test_worker_continues_after_processing_cycle_failure(monkeypatch):
    worker = NotificationWorker(poll_interval_seconds=1)

    async def run_test():
        stop_event = asyncio.Event()
        loop = asyncio.get_running_loop()
        calls = []

        def fake_process_cycle():
            calls.append(True)

            if len(calls) == 1:
                raise RuntimeError("Temporary database failure")

            loop.call_soon_threadsafe(stop_event.set)

            return {
                "recovered_count": 0,
                "processed_count": 0,
                "results": [],
            }

        monkeypatch.setattr(
            worker,
            "process_cycle",
            fake_process_cycle,
        )

        await worker.run(stop_event)

        assert stop_event.is_set()
        assert len(calls) == 2

    asyncio.run(run_test())
