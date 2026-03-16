from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import Station
from app.db.session import session_scope


class StationService:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def get_all_station(self) -> list[Station]:
        with session_scope(self._session_factory) as session:
            statement = select(Station).order_by(Station.station_id)
            return list(session.scalars(statement).all())
