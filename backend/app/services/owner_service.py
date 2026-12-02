
from sqlalchemy.orm import Session

from app.repositories.owner_repository import OwnerRepository
from app.schemas.owner import OwnerCreate


class OwnerService:

    @staticmethod
    def register_owner(db: Session, owner_data: OwnerCreate):
        existing_owner = OwnerRepository.get_by_email(
            db,
            str(owner_data.email)
        )

        if existing_owner:
            raise ValueError(
                "An owner with this email address is already registered."
            )

        return OwnerRepository.create(
            db,
            owner_data.model_dump()
        )

    @staticmethod
    def get_owner(db: Session, owner_id: int):
        owner = OwnerRepository.get_by_id(db, owner_id)

        if owner is None:
            raise LookupError("Owner not found.")

        return owner

    @staticmethod
    def get_all_owners(db: Session):
        return OwnerRepository.get_all(db)
