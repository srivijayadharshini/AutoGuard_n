
from fastapi import FastAPI

from app.api.v1.router import api_router


app = FastAPI(
    title="AutoGuard API",
    description=(
        "Agentic AI-powered autonomous predictive maintenance, "
        "proactive service scheduling and manufacturing feedback system."
    ),
    version="1.0.0"
)


# Register version 1 API routes
app.include_router(
    api_router,
    prefix="/api/v1"
)


@app.get("/")
def home():
    return {
        "project": "AutoGuard",
        "message": "AutoGuard backend is running successfully.",
        "status": "online"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "AutoGuard Backend",
        "version": "1.0.0"
    }
