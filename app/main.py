import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.v1.router import router as api_v1_router
from app.broker.kafka import broker

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: подключаемся к Kafka
    logger.info("Starting Kafka broker...")
    await broker.start()
    logger.info("Kafka broker started")
    yield
    # Shutdown: закрываем соединение
    logger.info("Closing Kafka broker...")
    await broker.close()


app = FastAPI(
    title="Rolling Stock Operational Service",
    version="1.0.0",
    description="Оперативная регистрация событий движения подвижного состава",
    lifespan=lifespan,
)

app.include_router(api_v1_router)


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok", "service": "operational"}
