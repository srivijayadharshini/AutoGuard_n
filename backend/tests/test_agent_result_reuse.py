
from app.agents.fault_diagnosis_agent import FaultDiagnosisAgent
from app.agents.risk_assessment_agent import RiskAssessmentAgent
from app.models.fault_event import FaultEvent
from app.models.diagnostic_report import DiagnosticReport
from app.models.risk_assessment import RiskAssessment


def test_fault_diagnosis_agent_reuses_existing_report(db_session):

    fault = db_session.query(FaultEvent).one()

    report = DiagnosticReport(
        fault_event_id=fault.id,
        probable_cause="Existing test cause",
        diagnosis_details="Existing diagnostic details",
        recommended_action="Inspect the test component",
        urgency_level="high",
        model_version="test-v1"
    )

    db_session.add(report)
    db_session.commit()
    db_session.refresh(report)

    result = FaultDiagnosisAgent().execute(
        db_session,
        {"fault_event_id": fault.id}
    )

    reports = (
        db_session.query(DiagnosticReport)
        .filter_by(fault_event_id=fault.id)
        .all()
    )

    assert result["status"] == "completed"
    assert result["output"]["diagnostic_report_id"] == report.id
    assert result["output"]["result_reused"] is True
    assert len(reports) == 1


def test_risk_assessment_agent_reuses_matching_assessment(
    db_session
):

    fault = db_session.query(FaultEvent).one()

    report = DiagnosticReport(
        fault_event_id=fault.id,
        probable_cause="Existing test cause",
        diagnosis_details="Existing diagnostic details",
        recommended_action="Inspect the test component",
        urgency_level="high",
        model_version="test-v1"
    )

    db_session.add(report)
    db_session.commit()
    db_session.refresh(report)

    assessment = RiskAssessment(
        fault_event_id=fault.id,
        diagnostic_report_id=report.id,
        risk_score=85,
        risk_category="high",
        maintenance_priority="urgent",
        immediate_service_required=True,
        assessment_explanation="Existing test assessment"
    )

    db_session.add(assessment)
    db_session.commit()
    db_session.refresh(assessment)

    result = RiskAssessmentAgent().execute(
        db_session,
        {
            "fault_event_id": fault.id,
            "diagnostic_report_id": report.id
        }
    )

    assessments = (
        db_session.query(RiskAssessment)
        .filter_by(
            fault_event_id=fault.id,
            diagnostic_report_id=report.id
        )
        .all()
    )

    assert result["status"] == "completed"
    assert result["output"]["risk_assessment_id"] == assessment.id
    assert result["output"]["result_reused"] is True
    assert len(assessments) == 1
