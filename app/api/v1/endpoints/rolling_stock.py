from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.broker.kafka import broker
from app.db.session import get_db
from app.models.models import RollingStock
from app.schemas.schemas import RollingStockCreate, RollingStockRead

router = APIRouter(prefix="/rolling-stock", tags=["Rolling Stock"])


@router.post("", response_model=RollingStockRead, status_code=status.HTTP_201_CREATED)
async def create_rolling_stock(payload: RollingStockCreate, db: AsyncSession = Depends(get_db)):
    rs = RollingStock(**payload.model_dump())
    db.add(rs)
    try:
        await db.commit()
        await db.refresh(rs)
    except IntegrityError as err:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Rolling stock with inventory number '{payload.inventory_number}' already exists"
            ),
        ) from err

    await broker.publish(
        {
            "id": rs.id,
            "type": rs.type.value,
            "inventory_number": rs.inventory_number,
            "status": rs.status.value,
        },
        topic="rolling_stock_events",
        key=rs.inventory_number.encode(),
    )

    return rs
