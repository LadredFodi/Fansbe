from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware

from config.settings import settings
from router import router as auth_router
from db import db as auth_db

app = FastAPI(root_path='/auth')

app.include_router(auth_router)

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
    async with auth_db.engine.begin() as conn:
        await conn.run_sync(auth_db.Base.metadata.create_all)

@app.on_event("shutdown")
async def shutdown():
    await auth_db.engine.dispose()


