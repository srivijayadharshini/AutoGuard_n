import imaplib
import logging
import re
from email import message_from_bytes
from email.header import decode_header
from email.policy import default
from email.utils import parseaddr

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.appointment import Appointment
from app.models.audit_log import AuditLog
from app.models.owner import Owner
from app.models.service_centre import ServiceCentre
from app.schemas.appointment import (
    AppointmentDecision,
    ServiceCentreDecision,
)
from app.services.appointment_action_token_service import (
    AppointmentActionTokenService,
)
from app.services.appointment_service import AppointmentService


logger = logging.getLogger(__name__)

REPLY_PATTERN = re.compile(
    r"^(ACCEPT|REJECT)\s+([A-Za-z0-9_-]{30,})$",
    re.IGNORECASE,
)


class InboundEmailService:

    @staticmethod
    def _decode_sender(raw_sender: str) -> str:
        parts = decode_header(raw_sender or "")
        decoded = "".join(
            part.decode(charset or "utf-8", errors="replace")
            if isinstance(part, bytes)
            else part
            for part, charset in parts
        )
        return parseaddr(decoded)[1].strip().lower()

    @staticmethod
    def _extract_reply(message) -> tuple[str, str] | None:
        body = ""

        if message.is_multipart():
            for part in message.walk():
                if (
                    part.get_content_type() == "text/plain"
                    and part.get_content_disposition() != "attachment"
                ):
                    try:
                        body = part.get_content()
                    except Exception:
                        continue
                    if body:
                        break
        elif message.get_content_type() == "text/plain":
            try:
                body = message.get_content()
            except Exception:
                return None

        if not isinstance(body, str):
            return None

        for line in body.splitlines():
            stripped = line.strip()

            if (
                stripped.startswith(">")
                or re.match(r"^(On .+wrote:|From:|Sent:|-----Original Message-----)",
                            stripped, re.IGNORECASE)
            ):
                break

            if not stripped:
                continue

            match = REPLY_PATTERN.fullmatch(stripped)
            if match:
                return match.group(1).upper(), match.group(2)

            # Do not interpret free-form text or quoted instructions.
            return None

        return None

    @staticmethod
    def _apply_reply(
        db: Session,
        sender: str,
        command: str,
        raw_token: str,
    ) -> bool:
        token_service = AppointmentActionTokenService

        token_record = token_service.get_valid_token(
            db,
            raw_token,
            token_service.ACTION_OWNER_EMAIL_REPLY,
        )
        actor_type = "owner"

        if token_record is None:
            token_record = token_service.get_valid_token(
                db,
                raw_token,
                token_service.ACTION_SERVICE_CENTRE_EMAIL_REPLY,
            )
            actor_type = "service_centre"

        if token_record is None:
            logger.warning("Inbound reply rejected: invalid or expired token.")
            return False

        appointment = db.get(Appointment, token_record.appointment_id)

        if appointment is None:
            return False

        if actor_type == "owner":
            actor = db.get(Owner, appointment.owner_id)

            if (
                actor is None
                or not actor.is_active
                or actor.email.strip().lower() != sender
            ):
                logger.warning("Inbound owner reply rejected: sender mismatch.")
                return False

            decision = AppointmentDecision(
                owner_response=(
                    "accepted" if command == "ACCEPT" else "rejected"
                )
            )

            AppointmentService.decide_appointment(
                db,
                appointment.id,
                decision,
                commit=False,
            )

            actor_id = str(actor.id)
            action = f"owner_email_{command.lower()}"
            description = (
                f"Owner decision {command.lower()} received through "
                f"verified email reply from {sender}."
            )

        else:
            actor = db.get(ServiceCentre, appointment.service_centre_id)

            if (
                actor is None
                or not actor.is_active
                or actor.email.strip().lower() != sender
            ):
                logger.warning(
                    "Inbound service-centre reply rejected: sender mismatch."
                )
                return False

            decision = ServiceCentreDecision(
                service_centre_response=(
                    "accepted" if command == "ACCEPT" else "rejected"
                ),
                service_centre_message=(
                    None if command == "ACCEPT"
                    else "Rejected via verified email reply."
                ),
            )

            AppointmentService.decide_by_service_centre(
                db,
                appointment.id,
                decision,
                commit=False,
            )

            actor_id = str(actor.id)
            action = f"service_centre_email_{command.lower()}"
            description = (
                f"Service-centre decision {command.lower()} received through "
                f"verified email reply from {sender}."
            )

        consumed = token_service.consume_token(
            db,
            token_record,
            commit=False,
        )

        if not consumed:
            raise ValueError("The email action token has already been used.")

        db.add(
            AuditLog(
                actor_type=actor_type,
                actor_id=actor_id,
                action=action,
                entity_type="appointment",
                entity_id=str(appointment.id),
                description=description,
            )
        )

        db.commit()
        return True

    @staticmethod
    def process_inbox(db: Session) -> dict:
        settings = get_settings()

        if not settings.INBOUND_EMAIL_ENABLED:
            return {"enabled": False, "processed": 0}

        if not settings.IMAP_USERNAME or not settings.IMAP_PASSWORD:
            logger.error("Inbound email enabled but IMAP credentials are missing.")
            return {"enabled": True, "processed": 0, "error": "Missing IMAP credentials."}

        connection = None
        processed = 0
        accepted = 0

        try:
            if settings.IMAP_USE_SSL:
                connection = imaplib.IMAP4_SSL(
                    settings.IMAP_HOST,
                    settings.IMAP_PORT,
                    timeout=20,
                )
            else:
                connection = imaplib.IMAP4(
                    settings.IMAP_HOST,
                    settings.IMAP_PORT,
                    timeout=20,
                )

            connection.login(
                settings.IMAP_USERNAME,
                settings.IMAP_PASSWORD,
            )

            status, _ = connection.select("INBOX")

            if status != "OK":
                raise RuntimeError("Could not select the IMAP inbox.")

            status, data = connection.uid("search", None, "UNSEEN")

            if status != "OK":
                raise RuntimeError("Could not search the IMAP inbox.")

            for uid in (data[0] or b"").split():
                try:
                    status, fetched = connection.uid(
                        "fetch",
                        uid,
                        "(RFC822)",
                    )

                    if status != "OK":
                        continue

                    raw_message = next(
                        (
                            item[1]
                            for item in fetched
                            if isinstance(item, tuple)
                            and isinstance(item[1], bytes)
                        ),
                        None,
                    )

                    if raw_message is None:
                        continue

                    message = message_from_bytes(
                        raw_message,
                        policy=default,
                    )

                    sender = InboundEmailService._decode_sender(
                        message.get("From", "")
                    )

                    reply = InboundEmailService._extract_reply(message)

                    if reply and sender:
                        command, raw_token = reply

                        try:
                            if InboundEmailService._apply_reply(
                                db,
                                sender,
                                command,
                                raw_token,
                            ):
                                accepted += 1
                        except Exception:
                            db.rollback()
                            logger.exception(
                                "Could not apply inbound appointment reply."
                            )

                    processed += 1

                finally:
                    # Do not repeatedly process malformed or unauthorized mail.
                    connection.uid(
                        "store",
                        uid,
                        "+FLAGS",
                        r"(\Seen)",
                    )

            return {
                "enabled": True,
                "processed": processed,
                "accepted": accepted,
            }

        except Exception:
            db.rollback()
            logger.exception("Inbound email polling failed.")
            return {
                "enabled": True,
                "processed": processed,
                "accepted": accepted,
                "error": "Inbound email polling failed. Check application logs.",
            }

        finally:
            if connection is not None:
                try:
                    connection.logout()
                except Exception:
                    pass
