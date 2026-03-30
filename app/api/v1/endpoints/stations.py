from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.models import Station
from app.schemas.schemas import StationCreate, StationRead

router = APIRouter(prefix="/stations", tags=["Stations"])


@router.post("", response_model=StationRead, status_code=status.HTTP_201_CREATED)
async def create_station(payload: StationCreate, db: AsyncSession = Depends(get_db)):
    station = Station(**payload.model_dump())
    db.add(station)
    try:
        await db.commit()
        await db.refresh(station)
    except IntegrityError as err:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Station with code '{payload.code}' already exists",
        ) from err
    return station
