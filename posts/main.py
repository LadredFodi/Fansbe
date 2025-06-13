from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware

from config.settings import settings
from router import router as posts_router
from db import db as posts_db


app = FastAPI(root_path="/posts")

app.include_router(posts_router)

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
    async with posts_db.engine.begin() as conn:
        await conn.run_sync(posts_db.Base.metadata.create_all)

@app.on_event("shutdown")
async def shutdown():
    await posts_db.engine.dispose()