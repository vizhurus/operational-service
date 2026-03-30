from datetime import datetime

from pydantic import BaseModel, Field

from app.models.models import EventType, RollingStockStatus, RollingStockType


# ── Station ────────────────────────────────────────────────────────────────
class StationCreate(BaseModel):
    code: str = Field(..., min_length=1, max_length=20, description="Код ЕКС станции")
    name: str = Field(..., min_length=1, max_length=200)
    region: str | None = Field(None, max_length=100)


class StationRead(StationCreate):
    id: int

    model_config = {"from_attributes": True}


# ── RollingStock ───────────────────────────────────────────────────────────
class RollingStockCreate(BaseModel):
    type: RollingStockType
    inventory_number: str = Field(..., min_length=1, max_length=50)
    status: RollingStockStatus = RollingStockStatus.active


class RollingStockRead(RollingStockCreate):
    id: int

    model_config = {"from_attributes": True}


# ── Trip ───────────────────────────────────────────────────────────────────
class TripCreate(BaseModel):
    rolling_stock_inventory_number: str = Field(..., min_length=1, max_length=50)
    from_station_code: str = Field(..., min_length=1, max_length=20)
    to_station_code: str = Field(..., min_length=1, max_length=20)
    planned_departure: datetime
    planned_arrival: datetime


class TripRead(TripCreate):
    id: int
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Events ─────────────────────────────────────────────────────────────────
class EventCreate(BaseModel):
    trip_id: int
    station_code: str = Field(..., min_length=1, max_length=20)
    rolling_stock_inventory_number: str = Field(..., min_length=1, max_length=50)
    timestamp: datetime


class EventRead(BaseModel):
    id: int
    event_id: str
    event_type: EventType
    timestamp: datetime
    station_code: str
    trip_id: int
    rolling_stock_inventory_number: str

    model_config = {"from_attributes": True}


# ── Kafka message ──────────────────────────────────────────────────────────
class KafkaEventMessage(BaseModel):
    event_id: str
    event_type: str
    rolling_stock_inventory_number: str
    station_code: str
    trip_id: int
    timestamp: str
