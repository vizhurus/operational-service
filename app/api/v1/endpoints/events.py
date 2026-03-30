from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.models import EventType
from app.schemas.schemas import EventCreate, EventRead
from app.services.event_service import register_event

router = APIRouter(prefix="/events", tags=["Events"])


@router.post("/arrival", response_model=EventRead, status_code=status.HTTP_201_CREATED)
async def arrival(payload: EventCreate, db: AsyncSession = Depends(get_db)):
    return await register_event(db, EventType.ARRIVAL, **payload.model_dump())


@router.post("/departure", response_model=EventRead, status_code=status.HTTP_201_CREATED)
async def departure(payload: EventCreate, db: AsyncSession = Depends(get_db)):
    return await register_event(db, EventType.DEPARTURE, **payload.model_dump())


@router.post("/idle/start", response_model=EventRead, status_code=status.HTTP_201_CREATED)
async def idle_start(payload: EventCreate, db: AsyncSession = Depends(get_db)):
    return await register_event(db, EventType.IDLE_START, **payload.model_dump())


@router.post("/idle/end", response_model=EventRead, status_code=status.HTTP_201_CREATED)
async def idle_end(payload: EventCreate, db: AsyncSession = Depends(get_db)):
    return await register_event(db, EventType.IDLE_END, **payload.model_dump())
