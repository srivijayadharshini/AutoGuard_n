
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.owner import Owner


class OwnerRepository:

    @staticmethod
    def create(db: Session, owner_data: dict) -> Owner:
        owner = Owner(**owner_data)

        db.add(owner)
        db.commit()
        db.refresh(owner)

        return owner

    @staticmethod
    def get_by_id(db: Session, owner_id: int) -> Owner | None:
        statement = select(Owner).where(Owner.id == owner_id)

        return db.scalar(statement)

    @staticmethod
    def get_by_email(db: Session, email: str) -> Owner | None:
        statement = select(Owner).where(Owner.email == email)

        return db.scalar(statement)

    @staticmethod
    def get_all(db: Session) -> list[Owner]:
        statement = select(Owner).order_by(Owner.id)

        return list(db.scalars(statement).all())
