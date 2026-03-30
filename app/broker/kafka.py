from faststream.kafka import KafkaBroker

from app.core.config import settings

broker = KafkaBroker(
    bootstrap_servers=settings.kafka_bootstrap_servers,
    # Партиционируем по ключу (rolling_stock_id) — порядок событий гарантирован
    # Настройки producer-а передаются через параметры KafkaBroker
)
