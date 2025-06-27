from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from db.db import AsyncSessionLocal
from db.models import Posts
from services.utils import decode_access_token


# Выбор всех постов
async def get_all_posts():
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Posts).options(selectinload(Posts.media))
        )
        return result.scalars().all()


# Получение постов конкретонго пользователя
async def get_my_posts(token: str) -> list[Posts]:
    user_id = decode_access_token(token)
    
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Posts).where(Posts.model_id==user_id).options(selectinload(Posts.media))
        )
        
        return result.scalars().all()


# Получить пост по ID
async def get_post_by_id(post_id: int):
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Posts).where(Posts.id == post_id).options(selectinload(Posts.media))
        )
        return result.scalars().first()