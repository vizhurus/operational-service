from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class RollingStockType(StrEnum):
    wagon = "wagon"
    locomotive = "locomotive"


class RollingStockStatus(StrEnum):
    active = "active"
    idle = "idle"
    maintenance = "maintenance"


class EventType(StrEnum):
    ARRIVAL = "ARRIVAL"
    DEPARTURE = "DEPARTURE"
    IDLE_START = "IDLE_START"
    IDLE_END = "IDLE_END"


class Station(Base):
    __tablename__ = "stations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    region: Mapped[str | None] = mapped_column(String(100), nullable=True)

    trips_from: Mapped[list["Trip"]] = relationship(
        "Trip", foreign_keys="Trip.from_station_code", back_populates="from_station"
    )
    trips_to: Mapped[list["Trip"]] = relationship(
        "Trip", foreign_keys="Trip.to_station_code", back_populates="to_station"
    )
    events: Mapped[list["Event"]] = relationship("Event", back_populates="station")


class RollingStock(Base):
    __tablename__ = "rolling_stock"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    type: Mapped[RollingStockType] = mapped_column(Enum(RollingStockType), nullable=False)
    inventory_number: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False, index=True
    )
    status: Mapped[RollingStockStatus] = mapped_column(
        Enum(RollingStockStatus),
        default=RollingStockStatus.active,
        nullable=False,
    )

    trips: Mapped[list["Trip"]] = relationship("Trip", back_populates="rolling_stock")


class Trip(Base):
    __tablename__ = "trips"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    rolling_stock_inventory_number: Mapped[str] = mapped_column(
        ForeignKey("rolling_stock.inventory_number"), nullable=False, index=True
    )
    from_station_code: Mapped[str] = mapped_column(
        ForeignKey("stations.code"), nullable=False
    )
    to_station_code: Mapped[str] = mapped_column(
        ForeignKey("stations.code"), nullable=False
    )
    planned_departure: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    planned_arrival: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    rolling_stock: Mapped["RollingStock"] = relationship("RollingStock", back_populates="trips")
    from_station: Mapped["Station"] = relationship(
        "Station", foreign_keys=[from_station_code], back_populates="trips_from"
    )
    to_station: Mapped["Station"] = relationship(
        "Station", foreign_keys=[to_station_code], back_populates="trips_to"
    )
    events: Mapped[list["Event"]] = relationship("Event", back_populates="trip")


class Event(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    event_id: Mapped[str] = mapped_column(String(36), unique=True, nullable=False, index=True)
    event_type: Mapped[EventType] = mapped_column(Enum(EventType), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    station_code: Mapped[str] = mapped_column(ForeignKey("stations.code"), nullable=False)
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id"), nullable=False)
    rolling_stock_inventory_number: Mapped[str] = mapped_column(
        ForeignKey("rolling_stock.inventory_number"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    station: Mapped["Station"] = relationship("Station", back_populates="events")
    trip: Mapped["Trip"] = relationship("Trip", back_populates="events")
