import pytest

from app.schemas.manufacturing_insight import ManufacturingInsightCreate
from app.services.manufacturing_insight_service import ManufacturingInsightService
from app.services.capa_action_service import CAPAActionService

from test_capa_workflow import create_rca, create_capa_data


def create_insight_data(**overrides):
    data = {
        "rca_record_id": None,
        "capa_action_id": None,
        "component_name": "Coolant Hose",
        "insight_category": "Material Quality",
        "insight_title": "Coolant hose degradation trend",
        "insight_description": (
            "Repeated coolant hose leakage indicates possible "
            "material durability concerns."
        ),
        "affected_vehicle_count": 12,
        "severity": "high",
        "recommended_manufacturing_action": (
            "Review hose material specifications and production quality."
        ),
    }

    data.update(overrides)
    return ManufacturingInsightCreate(**data)


def test_create_manufacturing_insight_linked_to_rca(
    db_session,
    owner,
    vehicle,
    service_centre,
    fault,
):
    rca = create_rca(db_session, owner, vehicle, service_centre, fault)

    insight = ManufacturingInsightService.create_insight(
        db_session,
        create_insight_data(rca_record_id=rca.id),
    )

    assert insight.id is not None
    assert insight.rca_record_id == rca.id
    assert insight.capa_action_id is None
    assert insight.component_name == "Coolant Hose"
    assert insight.affected_vehicle_count == 12
    assert insight.severity == "high"
    assert insight.status == "pending_review"


def test_create_manufacturing_insight_linked_to_capa(
    db_session,
    owner,
    vehicle,
    service_centre,
    fault,
):
    rca = create_rca(db_session, owner, vehicle, service_centre, fault)
    capa = CAPAActionService.create_capa_action(
        db_session,
        create_capa_data(rca),
    )

    insight = ManufacturingInsightService.create_insight(
        db_session,
        create_insight_data(capa_action_id=capa.id),
    )

    assert insight.id is not None
    assert insight.capa_action_id == capa.id
    assert insight.rca_record_id is None
    assert insight.status == "pending_review"


def test_create_manufacturing_insight_linked_to_rca_and_capa(
    db_session,
    owner,
    vehicle,
    service_centre,
    fault,
):
    rca = create_rca(db_session, owner, vehicle, service_centre, fault)
    capa = CAPAActionService.create_capa_action(
        db_session,
        create_capa_data(rca),
    )

    insight = ManufacturingInsightService.create_insight(
        db_session,
        create_insight_data(
            rca_record_id=rca.id,
            capa_action_id=capa.id,
        ),
    )

    assert insight.rca_record_id == rca.id
    assert insight.capa_action_id == capa.id


def test_reject_insight_without_rca_or_capa_reference(db_session):
    with pytest.raises(
        ValueError,
        match="RCA record or CAPA action reference is required",
    ):
        ManufacturingInsightService.create_insight(
            db_session,
            create_insight_data(),
        )


def test_reject_insight_for_nonexistent_rca(db_session):
    with pytest.raises(LookupError, match="RCA record not found"):
        ManufacturingInsightService.create_insight(
            db_session,
            create_insight_data(rca_record_id=99999),
        )


def test_reject_insight_for_nonexistent_capa(db_session):
    with pytest.raises(LookupError, match="CAPA action not found"):
        ManufacturingInsightService.create_insight(
            db_session,
            create_insight_data(capa_action_id=99999),
        )


def test_reject_mismatched_rca_and_capa_references(
    db_session,
    owner,
    vehicle,
    service_centre,
    fault,
):
    first_rca = create_rca(db_session, owner, vehicle, service_centre, fault)
    first_capa = CAPAActionService.create_capa_action(
        db_session,
        create_capa_data(first_rca),
    )

    second_rca = create_rca(db_session, owner, vehicle, service_centre, fault)

    with pytest.raises(
        ValueError,
        match="CAPA action does not belong to the specified RCA record",
    ):
        ManufacturingInsightService.create_insight(
            db_session,
            create_insight_data(
                rca_record_id=second_rca.id,
                capa_action_id=first_capa.id,
            ),
        )


def test_retrieve_manufacturing_insight_by_id_and_rca(
    db_session,
    owner,
    vehicle,
    service_centre,
    fault,
):
    rca = create_rca(db_session, owner, vehicle, service_centre, fault)

    insight = ManufacturingInsightService.create_insight(
        db_session,
        create_insight_data(rca_record_id=rca.id),
    )

    retrieved = ManufacturingInsightService.get_insight(
        db_session,
        insight.id,
    )
    insights = ManufacturingInsightService.get_insights_by_rca(
        db_session,
        rca.id,
    )

    assert retrieved.id == insight.id
    assert len(insights) == 1
    assert insights[0].id == insight.id


def test_retrieve_manufacturing_insights_by_capa(
    db_session,
    owner,
    vehicle,
    service_centre,
    fault,
):
    rca = create_rca(db_session, owner, vehicle, service_centre, fault)
    capa = CAPAActionService.create_capa_action(
        db_session,
        create_capa_data(rca),
    )

    insight = ManufacturingInsightService.create_insight(
        db_session,
        create_insight_data(capa_action_id=capa.id),
    )

    insights = ManufacturingInsightService.get_insights_by_capa(
        db_session,
        capa.id,
    )

    assert len(insights) == 1
    assert insights[0].id == insight.id


def test_reject_retrieval_of_nonexistent_manufacturing_insight(db_session):
    with pytest.raises(
        LookupError,
        match="Manufacturing insight not found",
    ):
        ManufacturingInsightService.get_insight(db_session, 99999)


def test_reject_insight_lookup_for_nonexistent_rca(db_session):
    with pytest.raises(LookupError, match="RCA record not found"):
        ManufacturingInsightService.get_insights_by_rca(
            db_session,
            99999,
        )


def test_reject_insight_lookup_for_nonexistent_capa(db_session):
    with pytest.raises(LookupError, match="CAPA action not found"):
        ManufacturingInsightService.get_insights_by_capa(
            db_session,
            99999,
        )
