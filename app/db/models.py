from __future__ import annotations

from datetime import date

from sqlalchemy import BigInteger, Date, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


bigint_pk = BigInteger().with_variant(Integer, "sqlite")
bigint_value = BigInteger().with_variant(Integer, "sqlite")


class IdMember(Base):
    __tablename__ = "id_members"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)


class Station(Base):
    __tablename__ = "station"

    station_id: Mapped[int] = mapped_column(bigint_pk, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    pump_list: Mapped[list["Pump"]] = relationship(back_populates="station")

    def __str__(self) -> str:
        return f"станция {self.name}"


class Status(Base):
    __tablename__ = "status"

    status_id: Mapped[int] = mapped_column(bigint_pk, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    pump_list: Mapped[list["Pump"]] = relationship(back_populates="status")

    def __str__(self) -> str:
        return f" состояние {self.name}"


class Pump(Base):
    __tablename__ = "pump"

    pump_id: Mapped[int] = mapped_column(bigint_pk, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    note: Mapped[str] = mapped_column(String(512), nullable=False, default="")
    date_vibro_diagnostic: Mapped[date] = mapped_column(
        "date_vibro_diagnostic",
        Date,
        nullable=False,
    )
    station_id: Mapped[int | None] = mapped_column(
        ForeignKey("station.station_id"),
        nullable=True,
    )
    status_id: Mapped[int | None] = mapped_column(
        ForeignKey("status.status_id"),
        nullable=True,
    )
    station: Mapped[Station | None] = relationship(back_populates="pump_list")
    status: Mapped[Status | None] = relationship(back_populates="pump_list")

    def __str__(self) -> str:
        return f"Насос{{номер='{self.name}', {self.station}, {self.status}}}"


class ServiceRequest(Base):
    __tablename__ = "service_request"

    service_request_id: Mapped[int] = mapped_column(bigint_pk, primary_key=True, autoincrement=True)
    request_number: Mapped[int] = mapped_column(bigint_value, unique=True, nullable=False, index=True)
    source_kind: Mapped[str] = mapped_column(String(64), nullable=False)
    source_sheet: Mapped[str] = mapped_column(String(255), nullable=False)
    request_type: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    system_type: Mapped[str | None] = mapped_column(Text, nullable=True)
    locality: Mapped[str | None] = mapped_column(Text, nullable=True)
    department: Mapped[str | None] = mapped_column(Text, nullable=True)
    responsibility_zone: Mapped[str | None] = mapped_column(Text, nullable=True)
    ownership: Mapped[str | None] = mapped_column(Text, nullable=True)
    pipeline_year: Mapped[str | None] = mapped_column(Text, nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    manifestation: Mapped[str | None] = mapped_column(Text, nullable=True)
    consequences: Mapped[str | None] = mapped_column(Text, nullable=True)
    repair_group: Mapped[str | None] = mapped_column(Text, nullable=True)
    diameter: Mapped[str | None] = mapped_column(Text, nullable=True)
    material: Mapped[str | None] = mapped_column(Text, nullable=True)
    inventory_number: Mapped[str | None] = mapped_column(Text, nullable=True)
    journal_number: Mapped[str | None] = mapped_column(Text, nullable=True)
    damage_type: Mapped[str | None] = mapped_column(Text, nullable=True)
    applicant: Mapped[str | None] = mapped_column(Text, nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    regime_object: Mapped[str | None] = mapped_column(Text, nullable=True)
    equipment_type: Mapped[str | None] = mapped_column(Text, nullable=True)
    equipment_number: Mapped[str | None] = mapped_column(Text, nullable=True)
    work_type: Mapped[str | None] = mapped_column(Text, nullable=True)
    damage_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    request_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    closed_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    search_text: Mapped[str] = mapped_column(Text, nullable=False, default="")

    @property
    def display_location(self) -> str:
        for value in (self.address, self.regime_object, self.locality):
            if value:
                return value
        return f"заявка {self.request_number}"

