from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, sessionmaker

from app.db.models import Pump, Station, Status
from app.db.session import session_scope
from app.schemas import ParsedPump


class PumpService:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def save(self, parsed_pump: ParsedPump) -> None:
        with session_scope(self._session_factory) as session:
            existing_pump = self._find_pump(session, parsed_pump.name, parsed_pump.station_name)
            if existing_pump is not None:
                if parsed_pump.date_vibro_diagnostic > existing_pump.date_vibro_diagnostic:
                    self._update(existing_pump, parsed_pump, session)
                return

            station = self._get_or_create_station(session, parsed_pump.station_name)
            status = self._get_or_create_status(session, parsed_pump.status_name)
            session.add(
                Pump(
                    name=parsed_pump.name,
                    note=parsed_pump.note or "",
                    date_vibro_diagnostic=parsed_pump.date_vibro_diagnostic,
                    station=station,
                    status=status,
                )
            )

    def get_pumps_from_station(self, station_name: str) -> list[Pump]:
        with session_scope(self._session_factory) as session:
            statement = (
                select(Pump)
                .join(Pump.station)
                .options(joinedload(Pump.station), joinedload(Pump.status))
                .where(Station.name.contains(station_name))
            )
            return list(session.scalars(statement).unique().all())

    def get_pumps_by_status(self, status_name: str) -> list[Pump]:
        with session_scope(self._session_factory) as session:
            statement = (
                select(Pump)
                .join(Pump.status)
                .options(joinedload(Pump.station), joinedload(Pump.status))
                .where(Status.name == status_name)
            )
            return list(session.scalars(statement).unique().all())

    @staticmethod
    def _find_pump(session: Session, pump_name: str, station_name: str) -> Pump | None:
        statement = (
            select(Pump)
            .join(Pump.station)
            .options(joinedload(Pump.station), joinedload(Pump.status))
            .where(Pump.name == pump_name, Station.name == station_name)
        )
        return session.scalars(statement).first()

    @staticmethod
    def _get_or_create_station(session: Session, station_name: str) -> Station:
        statement = select(Station).where(Station.name == station_name)
        station = session.scalars(statement).first()
        if station is None:
            station = Station(name=station_name)
            session.add(station)
        return station

    @staticmethod
    def _get_or_create_status(session: Session, status_name: str) -> Status:
        statement = select(Status).where(Status.name == status_name)
        status = session.scalars(statement).first()
        if status is None:
            status = Status(name=status_name)
            session.add(status)
        return status

    def _update(self, existing_pump: Pump, parsed_pump: ParsedPump, session: Session) -> None:
        existing_pump.note = parsed_pump.note or ""
        existing_pump.status = self._get_or_create_status(session, parsed_pump.status_name)
        existing_pump.date_vibro_diagnostic = parsed_pump.date_vibro_diagnostic
