
import asyncio
import logging
import re
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.services.notification_worker import NotificationWorker

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    worker_task = None
    stop_event = None

    if settings.NOTIFICATION_WORKER_ENABLED:
        worker = NotificationWorker(
            poll_interval_seconds=(
                settings.NOTIFICATION_WORKER_POLL_INTERVAL_SECONDS
            ),
            batch_size=settings.NOTIFICATION_WORKER_BATCH_SIZE,
            stale_timeout_minutes=(
                settings.NOTIFICATION_STALE_CLAIM_TIMEOUT_MINUTES
            ),
        )

        stop_event = asyncio.Event()
        worker_task = asyncio.create_task(
            worker.run(stop_event),
            name="autoguard-notification-worker",
        )

        logger.info("Notification background worker enabled.")
    else:
        logger.info("Notification background worker is disabled.")

    try:
        yield
    finally:
        if stop_event is not None:
            stop_event.set()

        if worker_task is not None:
            await worker_task


app = FastAPI(
    title="AutoGuard API",
    description=(
        "Agentic AI-powered autonomous predictive maintenance, "
        "proactive service scheduling and manufacturing feedback system."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


@app.middleware("http")
async def restrict_public_access(request: Request, call_next):
    settings = get_settings()

    if not settings.PUBLIC_ACTION_ONLY_MODE:
        return await call_next(request)

    path = request.url.path
    method = request.method

    is_acceptance_page = (
        method == "GET"
        and re.fullmatch(
            r"/api/v1/appointments/actions/service-centre/[^/]+",
            path,
        )
        is not None
    )

    is_acceptance_submission = (
        method == "POST"
        and re.fullmatch(
            r"/api/v1/appointments/actions/service-centre/[^/]+/accept",
            path,
        )
        is not None
    )

    if is_acceptance_page or is_acceptance_submission:
        return await call_next(request)

    return JSONResponse(
        status_code=404,
        content={
            "detail": (
                "This endpoint is unavailable in public demo mode."
            )
        },
    )


app.include_router(api_router, prefix="/api/v1")


@app.get("/")
def home():
    return {
        "project": "AutoGuard",
        "message": "AutoGuard backend is running successfully.",
        "status": "online",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "AutoGuard Backend",
        "version": "1.0.0",
    }
