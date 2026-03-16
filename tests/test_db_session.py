from __future__ import annotations

from unittest import TestCase

from sqlalchemy.pool import NullPool

from app.db.session import create_session_factory


class SessionFactoryTests(TestCase):
    def test_uses_null_pool_for_postgres(self) -> None:
        engine, _ = create_session_factory(
            "postgresql+psycopg://user:pass@localhost:5432/novogor"
        )
        try:
            self.assertIsInstance(engine.pool, NullPool)
        finally:
            engine.dispose()

    def test_supports_sqlite_without_null_pool(self) -> None:
        engine, _ = create_session_factory("sqlite://")
        try:
            self.assertNotIsInstance(engine.pool, NullPool)
        finally:
            engine.dispose()
