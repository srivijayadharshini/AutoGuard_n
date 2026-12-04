import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[1]

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import Base
import app.models

from app.models.owner import Owner
from app.models.vehicle import Vehicle
from app.models.fault_event import FaultEvent
from app.models.service_centre import ServiceCentre
from datetime import date
from app.models.vehicle_ownership import VehicleOwnership
@pytest.fixture
def db_session(tmp_path):
    database_path = tmp_path / "test_autoguard.db"

    test_engine = create_engine(
        f"sqlite:///{database_path.as_posix()}",
        connect_args={"check_same_thread": False},
        echo=False,
    )

    @event.listens_for(test_engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=test_engine)

    TestSession = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False,
    )

    db = TestSession()

    try:
        owner = Owner(
            full_name="Pytest Test Owner",
            email="pytest.owner@example.com",
            phone="+919000000001",
            is_active=True,
        )

        vehicle = Vehicle(
            registration_number="PYTEST-001",
            vin="PYTESTVIN000000001",
            manufacturer="Test Motors",
            model_name="Test Model",
            manufacturing_year=2025,
            fuel_type="Petrol",
        )

        db.add_all([owner, vehicle])
        db.flush()

        fault = FaultEvent(
            vehicle_id=vehicle.id,
            telemetry_record_id=None,
            fault_code="TEST_FAULT",
            fault_title="Test Engine Fault",
            description="A test fault for notification delivery testing.",
            severity="high",
            risk_score=85,
            status="detected",
            occurrence_count=1,
        )

        db.add(fault)
        db.commit()

        yield db

    finally:
        db.close()
        Base.metadata.drop_all(bind=test_engine)
        test_engine.dispose()



@pytest.fixture
def owner(db_session):
    return db_session.query(Owner).first()


@pytest.fixture
def vehicle(db_session):
    return db_session.query(Vehicle).first()


@pytest.fixture
def fault(db_session):
    return db_session.query(FaultEvent).first()


@pytest.fixture
def vehicle_ownership(db_session, owner, vehicle):
    ownership = VehicleOwnership(
        vehicle_id=vehicle.id,
        owner_id=owner.id,
        start_date=date.today(),
        end_date=None,
    )

    db_session.add(ownership)
    db_session.commit()
    db_session.refresh(ownership)

    return ownership


@pytest.fixture
def service_centre(db_session):
    centre = ServiceCentre(
        centre_name="Pytest Service Centre",
        email="pytest.service@example.com",
        phone="+919000000002",
        address="Test Road",
        city="Pollachi",
        state="Tamil Nadu",
        is_active=True,
    )

    db_session.add(centre)
    db_session.commit()
    db_session.refresh(centre)

    return centre



from app.models.vehicle_ownership import VehicleOwnership
