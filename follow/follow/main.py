import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware

from database.db import setup_db
from services.kafka_consumer import kafka_consumer
from config.settings import settings
from router import router

logger = logging.getLogger(__name__)

app = FastAPI(
    root_path="/follows",
    title="Follows Micro",
    version="0.1"
)

app.include_router(router)

app.add_middleware(SessionMiddleware, secret_key=settings.SECRET_KEY)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    logger.info("Starting application...")
    
    # Инициализируем базу данных
    try:
        await setup_db()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise
    
    await kafka_consumer.start_consumer()
    
    # Проверяем, что консьюмер запустился
    if not kafka_consumer.consumer or kafka_consumer._connection_failed:
        logger.error("Failed to start Kafka consumer during startup!")
    else:
        logger.info("Kafka consumer successfully started")


@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Shutting down application...")
    await kafka_consumer.stop_consumer()
