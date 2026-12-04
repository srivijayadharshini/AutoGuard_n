
from sqlalchemy.orm import Session

from app.models.fault_event import FaultEvent
from app.models.telemetry_record import TelemetryRecord
from app.repositories.fault_event_repository import FaultEventRepository
from app.repositories.vehicle_repository import VehicleRepository


class FaultDetectionService:

    # Demonstration thresholds only.
    # These require calibration for each vehicle model.

    THRESHOLDS = {
        "engine_temperature": 110.0,
        "vibration_level": 7.0,
        "battery_voltage": 11.5,
        "engine_rpm": 6000.0,
    }

    # Recovery thresholds introduce hysteresis.
    # This helps prevent repeated opening and closing
    # when readings fluctuate near the fault threshold.

    RECOVERY_THRESHOLDS = {
        "engine_temperature": 105.0,
        "vibration_level": 6.5,
        "battery_voltage": 11.8,
        "engine_rpm": 5800.0,
    }

    FAULT_DETAILS = {
        "engine_temperature": {
            "fault_code": "ENG_TEMP_HIGH",
            "fault_title": "High Engine Temperature",
            "severity": "high",
            "risk_score": 85.0,
        },
        "vibration_level": {
            "fault_code": "ENG_VIB_HIGH",
            "fault_title": "Excessive Vibration",
            "severity": "medium",
            "risk_score": 65.0,
        },
        "battery_voltage": {
            "fault_code": "BAT_VOLT_LOW",
            "fault_title": "Low Battery Voltage",
            "severity": "high",
            "risk_score": 80.0,
        },
        "engine_rpm": {
            "fault_code": "ENG_RPM_HIGH",
            "fault_title": "High Engine RPM",
            "severity": "medium",
            "risk_score": 60.0,
        },
    }

    @classmethod
    def _evaluate_reading(
        cls,
        field: str,
        value: float
    ) -> dict | None:

        threshold = cls.THRESHOLDS[field]

        abnormal = False

        if field == "battery_voltage":
            abnormal = 0 < value < threshold
        else:
            abnormal = value > threshold

        if not abnormal:
            return None

        details = cls.FAULT_DETAILS[field].copy()

        details["description"] = (
            f"{field.replace('_', ' ').title()} reached {value}, "
            f"exceeding the demonstration threshold of {threshold}."
        )

        return details

    @classmethod
    def _is_recovered(
        cls,
        field: str,
        value: float
    ) -> bool:

        recovery_threshold = cls.RECOVERY_THRESHOLDS[field]

        if field == "battery_voltage":
            return value >= recovery_threshold

        return value <= recovery_threshold

    @classmethod
    def analyze_telemetry(
        cls,
        db: Session,
        telemetry: TelemetryRecord
    ) -> list[FaultEvent]:

        vehicle = VehicleRepository.get_by_id(
            db,
            telemetry.vehicle_id
        )

        if vehicle is None:
            raise LookupError("Vehicle not found.")

        monitored_fields = list(cls.THRESHOLDS.keys())

        affected_faults = []

        observed_at = telemetry.recorded_at

        for field in monitored_fields:

            value = getattr(telemetry, field)

            # Missing sensor data must not create or resolve faults.
            if value is None:
                continue

            fault_data = cls._evaluate_reading(field, value)

            details = cls.FAULT_DETAILS[field]

            active_fault = FaultEventRepository.get_active_by_code(
                db,
                telemetry.vehicle_id,
                details["fault_code"]
            )

            if fault_data is not None:

                if active_fault is not None:

                    # Existing episode continues.
                    fault = FaultEventRepository.update_observation(
                        db,
                        active_fault,
                        telemetry.id,
                        observed_at
                    )

                else:

                    # No active episode: create a new one.
                    fault_data["vehicle_id"] = telemetry.vehicle_id
                    fault_data["telemetry_record_id"] = telemetry.id
                    fault_data["status"] = "detected"
                    fault_data["occurrence_count"] = 1
                    fault_data["last_seen_at"] = observed_at

                    fault = FaultEventRepository.create(
                        db,
                        fault_data
                    )

                affected_faults.append(fault)

            elif active_fault is not None:

                # Close the episode only after the reading
                # reaches the configured recovery threshold.
                if cls._is_recovered(field, value):

                    fault = FaultEventRepository.resolve(
                        db,
                        active_fault,
                        observed_at
                    )

                    affected_faults.append(fault)

        return affected_faults


    @classmethod
    def analyze_telemetry_with_new_faults(
        cls,
        db: Session,
        telemetry: TelemetryRecord
    ) -> tuple[list[FaultEvent], list[FaultEvent]]:

        vehicle = VehicleRepository.get_by_id(
            db,
            telemetry.vehicle_id
        )

        if vehicle is None:
            raise LookupError("Vehicle not found.")

        monitored_fields = list(cls.THRESHOLDS.keys())

        affected_faults = []
        newly_detected_faults = []

        observed_at = telemetry.recorded_at

        for field in monitored_fields:

            value = getattr(telemetry, field)

            if value is None:
                continue

            fault_data = cls._evaluate_reading(field, value)

            details = cls.FAULT_DETAILS[field]

            active_fault = FaultEventRepository.get_active_by_code(
                db,
                telemetry.vehicle_id,
                details["fault_code"]
            )

            if fault_data is not None:

                if active_fault is not None:

                    fault = FaultEventRepository.update_observation(
                        db,
                        active_fault,
                        telemetry.id,
                        observed_at
                    )

                else:

                    fault_data["vehicle_id"] = telemetry.vehicle_id
                    fault_data["telemetry_record_id"] = telemetry.id
                    fault_data["status"] = "detected"
                    fault_data["occurrence_count"] = 1
                    fault_data["last_seen_at"] = observed_at

                    fault = FaultEventRepository.create(
                        db,
                        fault_data
                    )

                    newly_detected_faults.append(fault)

                affected_faults.append(fault)

            elif active_fault is not None:

                if cls._is_recovered(field, value):

                    fault = FaultEventRepository.resolve(
                        db,
                        active_fault,
                        observed_at
                    )

                    affected_faults.append(fault)

        return affected_faults, newly_detected_faults
