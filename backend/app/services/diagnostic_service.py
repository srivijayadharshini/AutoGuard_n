
from sqlalchemy.orm import Session

from app.models.fault_event import FaultEvent
from app.repositories.diagnostic_report_repositories import (
    DiagnosticReportRepository
)
from app.repositories.fault_event_repository import FaultEventRepository
from app.repositories.telemetry_repository import TelemetryRepository
from app.repositories.vehicle_repository import VehicleRepository


class DiagnosticService:

    @staticmethod
    def diagnose_fault(
        db: Session,
        fault_event_id: int
    ):

        # 1. Retrieve the fault event
        fault = FaultEventRepository.get_by_id(
            db,
            fault_event_id
        )

        if fault is None:
            raise LookupError("Fault event not found.")

        # 2. Retrieve associated vehicle
        vehicle = VehicleRepository.get_by_id(
            db,
            fault.vehicle_id
        )

        if vehicle is None:
            raise LookupError("Vehicle not found.")

        # 3. Retrieve the telemetry that triggered the fault
        telemetry = None

        if fault.telemetry_record_id is not None:
            telemetry = TelemetryRepository.get_by_id(
                db,
                fault.telemetry_record_id
            )

        # 4. Analyze the fault using explainable diagnostic rules
        diagnostic = DiagnosticService._analyze_fault(
            fault,
            telemetry,
            vehicle
        )

        # 5. Save the diagnostic report
        return DiagnosticReportRepository.create(
            db,
            {
                "fault_event_id": fault.id,
                **diagnostic
            }
        )

    @staticmethod
    def _analyze_fault(
        fault: FaultEvent,
        telemetry,
        vehicle
    ) -> dict:

        fault_code = fault.fault_code

        diagnostic_rules = {

            "ENG_TEMP_HIGH": {
                "probable_cause": (
                    "Possible engine cooling system abnormality."
                ),
                "diagnosis_details": (
                    "The engine temperature exceeded the configured "
                    "demonstration threshold. Possible contributing "
                    "factors include insufficient coolant, cooling fan "
                    "malfunction, radiator restriction or heavy engine load."
                ),
                "recommended_action": (
                    "Inspect coolant level, cooling fan operation, "
                    "radiator condition and cooling system circulation."
                ),
                "urgency_level": "high"
            },

            "ENG_VIB_HIGH": {
                "probable_cause": (
                    "Possible abnormal engine vibration or imbalance."
                ),
                "diagnosis_details": (
                    "The vibration reading exceeded the configured "
                    "demonstration threshold. Possible causes include "
                    "engine mount deterioration, rotating component "
                    "imbalance or abnormal combustion."
                ),
                "recommended_action": (
                    "Inspect engine mounts, rotating components and "
                    "engine operation for abnormal vibration."
                ),
                "urgency_level": "medium"
            },

            "BAT_VOLT_LOW": {
                "probable_cause": (
                    "Possible battery, charging system or electrical issue."
                ),
                "diagnosis_details": (
                    "Battery voltage fell below the configured "
                    "demonstration threshold. Possible causes include "
                    "battery degradation, charging system malfunction "
                    "or excessive electrical load."
                ),
                "recommended_action": (
                    "Test battery health, alternator output, charging "
                    "connections and electrical load."
                ),
                "urgency_level": "high"
            },

            "ENG_RPM_HIGH": {
                "probable_cause": (
                    "Possible engine overspeed or abnormal RPM condition."
                ),
                "diagnosis_details": (
                    "Engine RPM exceeded the configured demonstration "
                    "threshold. The operating condition and vehicle "
                    "context require inspection."
                ),
                "recommended_action": (
                    "Inspect engine operating conditions, RPM sensor "
                    "readings and relevant engine control data."
                ),
                "urgency_level": "medium"
            }
        }

        result = diagnostic_rules.get(
            fault_code,
            {
                "probable_cause": (
                    "Cause not established by the current diagnostic rules."
                ),
                "diagnosis_details": (
                    "The fault code has no dedicated diagnostic rule. "
                    "Further technical inspection is required."
                ),
                "recommended_action": (
                    "Perform a detailed inspection using appropriate "
                    "vehicle diagnostic equipment."
                ),
                "urgency_level": "medium"
            }
        ).copy()

        # Include available telemetry evidence
        if telemetry is not None:
            result["diagnosis_details"] += (
                f" Associated telemetry record: {telemetry.id}."
            )

        # Clearly identify the rule-based demonstration engine
        result["confidence_score"] = None
        result["estimated_rul_days"] = None
        result["model_version"] = "rule-engine-v1"

        return result
