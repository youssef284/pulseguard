"""Database connection for the telemetry service.

The address comes from DATABASE_URL, for example
postgresql+psycopg://telemetry_user:PASSWORD@postgres:5432/telemetry_db
When DATABASE_URL is not set, the service keeps readings in memory instead.
"""

import os
from typing import Optional

from sqlalchemy import Engine, create_engine


def database_url(variable: str = "DATABASE_URL") -> Optional[str]:
    """The URL in that environment variable with the psycopg 3 driver filled in,
    or None if it is unset. The tests read TEST_DATABASE_URL the same way."""
    url = os.environ.get(variable, "").strip()
    if not url:
        return None
    # A plain postgresql:// URL would make SQLAlchemy look for psycopg2,
    # which is not installed. Point it at psycopg 3 instead.
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


def make_engine(url: str) -> Engine:
    # pool_pre_ping replaces connections that died, e.g. after a Postgres restart.
    return create_engine(url, pool_pre_ping=True)
