import asyncio
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer
from starlette.middleware.sessions import SessionMiddleware

from config.settings import settings
from router import router
from db import db
from services.kafka_consumer import kafka_consumer

logging.basicConfig(level=logging.INFO)

security = HTTPBearer()

app = FastAPI(
    root_path="/users",
    title="Users Micro",
    version="0.1.1"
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
async def startup():
    async with db.engine.begin() as conn:
        await conn.run_sync(db.Base.metadata.create_all)
    
    asyncio.create_task(kafka_consumer.start_consumer())

@app.on_event("shutdown")
async def shutdown():
    await kafka_consumer.stop_consumer()
    await db.engine.dispose()