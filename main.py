import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware

from auth.config.settings import settings
from auth.router import router as auth_router
from posts.router import router as posts_router
from posts.db import db as posts_db
from auth.db import db as auth_db

app = FastAPI()

app.include_router(auth_router)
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
    async with auth_db.engine.begin() as conn:
        await conn.run_sync(auth_db.Base.metadata.create_all)

@app.on_event("shutdown")
async def shutdown():
    await posts_db.engine.dispose()
    await auth_db.engine.dispose()

if __name__ == '__main__':
    uvicorn.run(app, host='0.0.0.0', port=8000)


