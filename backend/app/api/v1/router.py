
from fastapi import APIRouter

from app.api.v1.endpoints import (
    owners,
    vehicles,
    ownership,
    vehicle_context,
    telemetry,
    faults,
    diagnostics,
    risk_assessments
)

from app.api.v1.appointments import router as appointments_router
from app.api.v1.service_centres import router as service_centres_router
from app.api.v1.repair_records import router as repair_records_router
from app.api.v1.repair_feedback import router as repair_feedback_router
from app.api.v1.rca_records import router as rca_records_router
from app.api.v1.capa_actions import router as capa_actions_router
from app.api.v1.manufacturing_insights import router as manufacturing_insights_router

api_router = APIRouter()


# Owner management endpoints
api_router.include_router(owners.router)

# Vehicle management endpoints
api_router.include_router(vehicles.router)

# Vehicle ownership management endpoints
api_router.include_router(ownership.router)

# Vehicle and current owner integration
api_router.include_router(vehicle_context.router)

# Telemetry management endpoints
api_router.include_router(telemetry.router)

# Fault management endpoints
api_router.include_router(faults.router)

# Diagnostic management endpoints
api_router.include_router(diagnostics.router)

# Risk assessment endpoints
api_router.include_router(risk_assessments.router)

api_router.include_router(appointments_router)

api_router.include_router(service_centres_router)

api_router.include_router(repair_records_router)
api_router.include_router(repair_feedback_router)
api_router.include_router(rca_records_router)
api_router.include_router(capa_actions_router)
api_router.include_router(manufacturing_insights_router)


@api_router.get("/status", tags=["System"])
def api_status():
    return {
        "project": "AutoGuard",
        "api_version": "v1",
        "status": "online",
        "message": "AutoGuard API router is working successfully."
    }
