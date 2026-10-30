"""A throwaway schema on TEST_DATABASE_URL for eval scripts, dropped when the run ends."""

import secrets
import sys
from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.pool import NullPool

from app.config import get_settings
from app.db.base import Base
from app.db.session import sqlalchemy_url


@contextmanager
def throwaway_schema() -> Iterator[Engine]:
    url = get_settings().test_database_url
    if not url:
        sys.exit("Set TEST_DATABASE_URL (a Neon test branch): evals need pgvector.")
    schema = f"eval_{secrets.token_hex(6)}"
    # Every statement names the schema itself, so nothing touches the real tables.
    engine = create_engine(sqlalchemy_url(url), poolclass=NullPool).execution_options(
        schema_translate_map={None: schema}
    )
    with engine.begin() as connection:
        connection.execute(text(f"CREATE SCHEMA {schema}"))
    try:
        Base.metadata.create_all(engine)
        yield engine
    finally:
        with engine.begin() as connection:
            connection.execute(text(f"DROP SCHEMA {schema} CASCADE"))
