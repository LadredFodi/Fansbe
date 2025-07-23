import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer
from starlette.middleware.sessions import SessionMiddleware

from config.settings import settings
from router import router
from db.db import setup_db

logging.basicConfig(level=logging.INFO)

security = HTTPBearer()

app = FastAPI(
    root_path="/stories",
    title="Stories Micro",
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
    await setup_db()

@app.on_event("shutdown")
async def shutdown():
    pass 