"""PostgreSQL connection and helper functions."""
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL, make_url

DB_DIR = Path(__file__).resolve().parent
load_dotenv(DB_DIR.parent / ".env", override=True, encoding="utf-8-sig")

DATABASE_URL = os.getenv("DATABASE_URL")
DB_NAME = os.getenv("PG_DATABASE", "voice_ai")


def get_engine(database=DB_NAME, **options):
    if DATABASE_URL:  # hosted database (Neon)
        url = make_url(DATABASE_URL).set(drivername="postgresql+psycopg2")
        options.setdefault("pool_pre_ping", True)  # replaces dropped connections
    else:  # local PostgreSQL
        url = URL.create(
            "postgresql+psycopg2",
            username=os.getenv("PG_USER", "postgres"),
            password=os.getenv("PG_PASSWORD"),
            host=os.getenv("PG_HOST", "localhost"),
            port=int(os.getenv("PG_PORT", "5432")),
            database=database,
        )
    return create_engine(url, **options)


def create_database_if_missing():
    if DATABASE_URL:  # Neon has already created the database
        return
    engine = get_engine("postgres", isolation_level="AUTOCOMMIT")
    with engine.connect() as conn:
        exists = conn.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :name"),
            {"name": DB_NAME},
        ).scalar()
        if not exists:
            conn.exec_driver_sql(f'CREATE DATABASE "{DB_NAME}"')
    engine.dispose()


def create_tables():
    sql = (DB_DIR / "schema.sql").read_text(encoding="utf-8-sig")
    with get_engine().begin() as conn:
        conn.exec_driver_sql(sql)


def get_tomorrow_schedule():
    sql = (DB_DIR / "tomorrow_schedule.sql").read_text(encoding="utf-8-sig")
    with get_engine().connect() as conn:
        return [dict(row) for row in conn.execute(text(sql)).mappings()]