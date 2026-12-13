import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, URL
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker, declarative_base

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))


def _require(name):
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing {name}. Add it to backend/.env")
    return value


drivername = "postgresql+psycopg"
try:
    import psycopg2
    drivername = "postgresql+psycopg2"
except ImportError:
    drivername = "postgresql+psycopg"

raw_database_url = os.getenv("DATABASE_URL")
if raw_database_url:
    DATABASE_URL = make_url(raw_database_url)
    if DATABASE_URL.drivername in ("postgres", "postgresql"):
        DATABASE_URL = DATABASE_URL.set(drivername=drivername)
else:
    DB_USER = _require("DB_USER")
    DB_PASSWORD = _require("DB_PASSWORD")
    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
    DB_PORT = int(os.getenv("DB_PORT", "5432"))
    DB_NAME = _require("DB_NAME")

    DATABASE_URL = URL.create(
        drivername=drivername,
        username=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT,
        database=DB_NAME
    )

engine = create_engine(DATABASE_URL, pool_pre_ping=True)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()