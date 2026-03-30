import uuid
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.broker.kafka import broker
from app.core.config import settings
from app.models.models import Event, EventType
from app.schemas.schemas import KafkaEventMessage


async def register_event(
    db: AsyncSession,
    event_type: EventType,
    trip_id: int,
    station_code: str,
    rolling_stock_inventory_number: str,
    timestamp: datetime,
) -> Event:
    event_id = str(uuid.uuid4())

    event = Event(
        event_id=event_id,
        event_type=event_type,
        timestamp=timestamp,
        station_code=station_code,
        trip_id=trip_id,
        rolling_stock_inventory_number=rolling_stock_inventory_number,
    )
    db.add(event)
    await db.commit()
    await db.refresh(event)

    topic = (
        settings.kafka_topic_idle
        if event_type in (EventType.IDLE_START, EventType.IDLE_END)
        else settings.kafka_topic_events
    )

    message = KafkaEventMessage(
        event_id=event_id,
        event_type=event_type.value,
        rolling_stock_inventory_number=rolling_stock_inventory_number,
        station_code=station_code,
        trip_id=trip_id,
        timestamp=timestamp.isoformat(),
    )

    # Публикуем через FastStream; ключ = inventory_number для гарантии порядка
    await broker.publish(
        message.model_dump(),
        topic=topic,
        key=rolling_stock_inventory_number.encode(),
    )

    return event
