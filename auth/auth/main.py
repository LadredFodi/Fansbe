import asyncio
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer
from starlette.middleware.sessions import SessionMiddleware

from config.settings import settings
from router import router
from db import db
from services.kafka_producer import kafka_producer

logging.basicConfig(level=logging.INFO)

security = HTTPBearer()

app = FastAPI(
    root_path="/auth",
    title="Auth Micro",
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
    
    asyncio.create_task(kafka_producer.start_producer())

@app.on_event("shutdown")
async def shutdown():
    await kafka_producer.stop_producer()
    await db.engine.dispose()