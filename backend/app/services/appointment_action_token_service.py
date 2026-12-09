import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.appointment_action_token import AppointmentActionToken


class AppointmentActionTokenService:
    ACTION_SERVICE_CENTRE_ACCEPT = "service_centre_accept"
    ACTION_OWNER_EMAIL_REPLY = "owner_email_reply"
    ACTION_SERVICE_CENTRE_EMAIL_REPLY = "service_centre_email_reply"

    @staticmethod
    def _hash_token(raw_token: str) -> str:
        return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()

    @staticmethod
    def issue_token(
        db: Session,
        appointment_id: int,
        action_type: str = ACTION_SERVICE_CENTRE_ACCEPT,
        commit: bool = True,
    ) -> str:
        settings = get_settings()

        if settings.APPOINTMENT_ACTION_TOKEN_EXPIRY_MINUTES < 1:
            raise ValueError("Token expiry must be at least one minute.")

        now = datetime.now(timezone.utc)
        expiry = now + timedelta(
            minutes=settings.APPOINTMENT_ACTION_TOKEN_EXPIRY_MINUTES
        )

        try:
            # Expire any earlier unused token for this appointment and action.
            db.query(AppointmentActionToken).filter(
                AppointmentActionToken.appointment_id == appointment_id,
                AppointmentActionToken.action_type == action_type,
                AppointmentActionToken.used_at.is_(None),
            ).update(
                {"expires_at": now},
                synchronize_session=False,
            )

            raw_token = secrets.token_urlsafe(32)

            token_record = AppointmentActionToken(
                appointment_id=appointment_id,
                action_type=action_type,
                token_hash=AppointmentActionTokenService._hash_token(raw_token),
                expires_at=expiry,
            )

            db.add(token_record)
            db.flush()

            if commit:
                db.commit()

            return raw_token

        except Exception:
            if commit:
                db.rollback()
            raise

    @staticmethod
    def get_valid_token(
        db: Session,
        raw_token: str,
        action_type: str = ACTION_SERVICE_CENTRE_ACCEPT,
    ) -> AppointmentActionToken | None:
        if not raw_token:
            return None

        now = datetime.now(timezone.utc)
        token_hash = AppointmentActionTokenService._hash_token(raw_token)

        return (
            db.query(AppointmentActionToken)
            .filter(
                AppointmentActionToken.token_hash == token_hash,
                AppointmentActionToken.action_type == action_type,
                AppointmentActionToken.used_at.is_(None),
                AppointmentActionToken.expires_at > now,
            )
            .first()
        )

    @staticmethod
    def consume_token(
        db: Session,
        token_record: AppointmentActionToken,
        commit: bool = True,
    ) -> bool:
        now = datetime.now(timezone.utc)

        try:
            updated_count = (
                db.query(AppointmentActionToken)
                .filter(
                    AppointmentActionToken.id == token_record.id,
                    AppointmentActionToken.used_at.is_(None),
                    AppointmentActionToken.expires_at > now,
                )
                .update(
                    {"used_at": now},
                    synchronize_session=False,
                )
            )

            if commit:
                db.commit()
            else:
                db.flush()

            return updated_count == 1

        except Exception:
            if commit:
                db.rollback()
            raise
