
from app.schemas.owner import OwnerCreate, OwnerResponse
from app.schemas.vehicle import VehicleCreate, VehicleResponse
from app.schemas.vehicle_ownership import (
    VehicleOwnershipCreate,
    VehicleOwnershipResponse,
    VehicleOwnershipTransfer
)
from app.schemas.service_centre import (
    ServiceCentreCreate,
    ServiceCentreResponse
)
from app.schemas.telemetry import TelemetryCreate, TelemetryResponse
from app.schemas.fault_event import FaultEventCreate, FaultEventResponse
from app.schemas.diagnostic_report import (
    DiagnosticReportCreate,
    DiagnosticReportResponse
)

from app.schemas.risk_assessment import (
    RiskAssessmentCreate,
    RiskAssessmentResponse
)


from app.schemas.appointment import (
    AppointmentCreate,
    AppointmentResponse,
    AppointmentDecision
)
from app.schemas.notification import (
    NotificationCreate,
    NotificationResponse
)
from app.schemas.repair_record import (
    RepairRecordCreate,
    RepairRecordResponse
)
from app.schemas.repair_feedback import (
    RepairFeedbackCreate,
    RepairFeedbackResponse
)
from app.schemas.rca_record import RCARecordCreate, RCARecordResponse
from app.schemas.capa_action import CAPAActionCreate, CAPAActionResponse
from app.schemas.manufacturing_insight import (
    ManufacturingInsightCreate,
    ManufacturingInsightResponse
)
from app.schemas.workflow_execution import (
    WorkflowExecutionCreate,
    WorkflowExecutionResponse
)
from app.schemas.agent_execution_log import (
    AgentExecutionLogCreate,
    AgentExecutionLogResponse
)
from app.schemas.audit_log import AuditLogCreate, AuditLogResponse


__all__ = [
    "OwnerCreate", "OwnerResponse",
    "VehicleCreate", "VehicleResponse",
    "VehicleOwnershipCreate", "VehicleOwnershipResponse",
    "ServiceCentreCreate", "ServiceCentreResponse",
    "TelemetryCreate", "TelemetryResponse",
    "FaultEventCreate", "FaultEventResponse",
    "DiagnosticReportCreate", "DiagnosticReportResponse",
    "RiskAssessmentCreate", "RiskAssessmentResponse",
    "AppointmentCreate", "AppointmentResponse", "AppointmentDecision",
    "NotificationCreate", "NotificationResponse",
    "RepairRecordCreate", "RepairRecordResponse",
    "RepairFeedbackCreate", "RepairFeedbackResponse",
    "RCARecordCreate", "RCARecordResponse",
    "CAPAActionCreate", "CAPAActionResponse",
    "ManufacturingInsightCreate", "ManufacturingInsightResponse",
    "WorkflowExecutionCreate", "WorkflowExecutionResponse",
    "AgentExecutionLogCreate", "AgentExecutionLogResponse",
    "AuditLogCreate", "AuditLogResponse",
]
