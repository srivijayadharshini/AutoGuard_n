
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.service_centre import ServiceCentre


class ServiceCentreRepository:

    @staticmethod
    def create(
        db: Session,
        centre_data: dict
    ) -> ServiceCentre:

        centre = ServiceCentre(**centre_data)

        try:
            db.add(centre)
            db.commit()
            db.refresh(centre)
            return centre

        except Exception:
            db.rollback()
            raise

    @staticmethod
    def get_by_id(
        db: Session,
        centre_id: int
    ) -> ServiceCentre | None:

        statement = select(ServiceCentre).where(
            ServiceCentre.id == centre_id
        )

        return db.scalar(statement)

    @staticmethod
    def get_all(
        db: Session,
        active_only: bool = False
    ) -> list[ServiceCentre]:

        statement = select(ServiceCentre)

        if active_only:
            statement = statement.where(
                ServiceCentre.is_active.is_(True)
            )

        statement = statement.order_by(
            ServiceCentre.centre_name.asc()
        )

        return list(db.scalars(statement).all())
