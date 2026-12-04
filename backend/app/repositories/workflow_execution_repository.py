
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.workflow_execution import WorkflowExecution


class WorkflowExecutionRepository:

    @staticmethod
    def create(
        db: Session,
        workflow_data: dict
    ) -> WorkflowExecution:

        workflow = WorkflowExecution(**workflow_data)

        try:
            db.add(workflow)
            db.commit()
            db.refresh(workflow)
            return workflow

        except IntegrityError:
            db.rollback()

            idempotency_key = workflow_data.get("idempotency_key")

            if idempotency_key:
                existing = (
                    WorkflowExecutionRepository.get_by_idempotency_key(
                        db,
                        idempotency_key
                    )
                )

                if existing is not None:
                    return existing

            raise

        except Exception:
            db.rollback()
            raise

    @staticmethod
    def get_by_id(
        db: Session,
        workflow_execution_id: int
    ) -> WorkflowExecution | None:

        statement = select(WorkflowExecution).where(
            WorkflowExecution.id == workflow_execution_id
        )

        return db.scalar(statement)

    @staticmethod
    def get_by_workflow_id(
        db: Session,
        workflow_id: str
    ) -> WorkflowExecution | None:

        statement = select(WorkflowExecution).where(
            WorkflowExecution.workflow_id == workflow_id
        )

        return db.scalar(statement)

    @staticmethod
    def get_by_idempotency_key(
        db: Session,
        idempotency_key: str
    ) -> WorkflowExecution | None:

        statement = select(WorkflowExecution).where(
            WorkflowExecution.idempotency_key == idempotency_key
        )

        return db.scalar(statement)



    @staticmethod
    def claim_pending(
        db: Session,
        workflow_execution_id: int
    ) -> WorkflowExecution | None:

        from datetime import datetime, timezone
        from sqlalchemy import update

        statement = (
            update(WorkflowExecution)
            .where(
                WorkflowExecution.id == workflow_execution_id,
                WorkflowExecution.status == "pending"
            )
            .values(
                status="running",
                current_step="initializing",
                started_at=datetime.now(timezone.utc)
            )
        )

        try:
            result = db.execute(statement)
            db.commit()

            if result.rowcount != 1:
                return None

            return WorkflowExecutionRepository.get_by_id(
                db,
                workflow_execution_id
            )

        except Exception:
            db.rollback()
            raise

    @staticmethod
    def claim_failed(
        db: Session,
        workflow_execution_id: int,
        max_retries: int = 3
    ) -> WorkflowExecution | None:

        from datetime import datetime, timezone
        from sqlalchemy import update

        if (
    not isinstance(max_retries, int)
    or isinstance(max_retries, bool)
    or max_retries < 1
):
            raise ValueError(
                "Maximum retries must be at least 1."
            )

        statement = (
            update(WorkflowExecution)
            .where(
                WorkflowExecution.id == workflow_execution_id,
                WorkflowExecution.status == "failed",
                WorkflowExecution.retry_count < max_retries,
                WorkflowExecution.current_step.in_([
                    "fault_diagnosis",
                    "risk_assessment"
                ])
            )
            .values(
                status="running",
                retry_count=WorkflowExecution.retry_count + 1,
                started_at=datetime.now(timezone.utc),
                completed_at=None
            )
        )

        try:
            result = db.execute(statement)
            db.commit()

            if result.rowcount != 1:
                return None

            return WorkflowExecutionRepository.get_by_id(
                db,
                workflow_execution_id
            )

        except Exception:
            db.rollback()
            raise


    @staticmethod
    def update(
        db: Session,
        workflow: WorkflowExecution,
        update_data: dict
    ) -> WorkflowExecution:

        allowed_fields = {
            "current_step",
            "status",
            "retry_count",
            "error_details",
            "started_at",
            "completed_at"
        }

        invalid_fields = set(update_data) - allowed_fields

        if invalid_fields:
            raise ValueError(
                f"Unsupported workflow fields: {sorted(invalid_fields)}"
            )

        try:
            for field, value in update_data.items():
                setattr(workflow, field, value)

            db.commit()
            db.refresh(workflow)

            return workflow

        except Exception:
            db.rollback()
            raise

    @staticmethod
    def get_pending(
        db: Session,
        limit: int = 50
    ) -> list[WorkflowExecution]:

        if not 1 <= limit <= 100:
            raise ValueError(
                "Workflow retrieval limit must be between 1 and 100."
            )

        statement = (
            select(WorkflowExecution)
            .where(WorkflowExecution.status == "pending")
            .order_by(
                WorkflowExecution.created_at.asc(),
                WorkflowExecution.id.asc()
            )
            .limit(limit)
        )

        return list(db.scalars(statement).all())
