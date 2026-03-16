from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.db.models import Base


def create_session_factory(database_url: str) -> tuple[object, sessionmaker[Session]]:
    connect_args: dict[str, object] = {}
    engine_kwargs: dict[str, object] = {
        "future": True,
    }

    if database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
        engine_kwargs["pool_pre_ping"] = True
    else:
        # The bot talks to Postgres infrequently, so fresh connections are
        # more reliable than a long-lived pool when the server drops idle sessions.
        engine_kwargs["poolclass"] = NullPool

    engine = create_engine(
        database_url,
        connect_args=connect_args,
        **engine_kwargs,
    )
    session_factory = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
        future=True,
    )
    return engine, session_factory


def init_database(engine: object) -> None:
    try:
        Base.metadata.create_all(bind=engine)
        _verify_service_request_access(engine)
    except ProgrammingError as exc:
        message = str(exc).lower()
        if "permission denied for schema" in message:
            raise RuntimeError(
                "Database user cannot create tables in the target schema. "
                "Create the service_request table once with a more privileged role "
                "or grant CREATE on that schema, then restart the app."
            ) from exc
        if "permission denied for table service_request" in message:
            raise RuntimeError(
                "Database user has no access to table service_request. "
                "Grant SELECT, INSERT, UPDATE, DELETE on the table and USAGE on its sequence, then restart the app."
            ) from exc
        raise


def _verify_service_request_access(engine: object) -> None:
    if getattr(engine.dialect, "name", "") != "postgresql":
        return

    with engine.connect() as connection:
        table_exists = connection.execute(
            text("SELECT to_regclass('public.service_request')")
        ).scalar_one()
        if table_exists is None:
            return

        privileges = connection.execute(
            text(
                """
                SELECT
                    has_schema_privilege(current_user, 'public', 'USAGE') AS schema_usage,
                    has_table_privilege(current_user, 'public.service_request', 'SELECT') AS can_select,
                    has_table_privilege(current_user, 'public.service_request', 'INSERT') AS can_insert,
                    has_table_privilege(current_user, 'public.service_request', 'UPDATE') AS can_update,
                    has_table_privilege(current_user, 'public.service_request', 'DELETE') AS can_delete,
                    CASE
                        WHEN to_regclass('public.service_request_service_request_id_seq') IS NULL THEN TRUE
                        ELSE has_sequence_privilege(
                            current_user,
                            'public.service_request_service_request_id_seq',
                            'USAGE, SELECT'
                        )
                    END AS seq_usage
                """
            )
        ).mappings().one()

        missing = [
            name
            for name, allowed in {
                "USAGE on schema public": privileges["schema_usage"],
                "SELECT on service_request": privileges["can_select"],
                "INSERT on service_request": privileges["can_insert"],
                "UPDATE on service_request": privileges["can_update"],
                "DELETE on service_request": privileges["can_delete"],
                "USAGE on service_request_service_request_id_seq": privileges["seq_usage"],
            }.items()
            if not allowed
        ]
        if missing:
            joined = ", ".join(missing)
            raise RuntimeError(
                "Database user does not have required privileges: "
                f"{joined}. Apply the GRANT script and restart the app."
            )


@contextmanager
def session_scope(session_factory: sessionmaker[Session]) -> Iterator[Session]:
    session = session_factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
