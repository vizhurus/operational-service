from fastapi import APIRouter

from app.api.v1.endpoints.events import router as events_router
from app.api.v1.endpoints.rolling_stock import router as rolling_stock_router
from app.api.v1.endpoints.stations import router as stations_router
from app.api.v1.endpoints.trips import router as trips_router

router = APIRouter(prefix="/api/v1")
router.include_router(stations_router)
router.include_router(rolling_stock_router)
router.include_router(trips_router)
router.include_router(events_router)
