
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker


# Project root: D:\AutoGuard
PROJECT_ROOT = Path(__file__).resolve().parents[3]

# SQLite database location
DATABASE_PATH = PROJECT_ROOT / "autoguard.db"

DATABASE_URL = f"sqlite:///{DATABASE_PATH.as_posix()}"


# Database engine
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False
)


# Enable SQLite foreign-key enforcement
@event.listens_for(engine, "connect")
def enable_foreign_keys(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


# Base class for all database models
class Base(DeclarativeBase):
    pass


# Database session factory
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False
)


# FastAPI database session dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Create all registered database tables
def create_tables():
    import app.models

    Base.metadata.create_all(bind=engine)
