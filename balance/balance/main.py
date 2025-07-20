from fastapi import FastAPI
import logging
import asyncio
from starlette.middleware.sessions import SessionMiddleware
from fastapi.middleware.cors import CORSMiddleware

from db.db import setup_db
from config.settings import settings
from services.kafka_consumer import kafka_consumer
from services.kafka_producer import kafka_producer
from router import router

logger = logging.getLogger(__name__)

app = FastAPI(
    root_path="/balance",
    title="Balance Micro",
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
    try:
        # Инициализируем базу данных
        await setup_db()
        logger.info("Database initialized successfully")
        
        # Запускаем Kafka producer
        await kafka_producer.start_producer()
        logger.info("Kafka producer started")
        
        # Запускаем Kafka consumer асинхронно, чтобы не блокировать запуск приложения
        asyncio.create_task(kafka_consumer.start_consumer())
        logger.info("Kafka consumer task started")
        
    except Exception as e:
        logger.error(f"Error during startup: {e}")
        raise


@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Shutting down application...")
    await kafka_consumer.stop_consumer()
    await kafka_producer.stop_producer()

