from sqlalchemy.orm import selectinload
from sqlalchemy import select, and_, func
from typing import List
from fastapi import HTTPException

from db.db import AsyncSessionLocal
from db.models import Posts, Tags, Likes, Poll, PollOption
from services.utils import decode_access_token


# Выбор всех постов
async def get_all_posts():
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Posts).options(
                selectinload(Posts.media),
                selectinload(Posts.tags),
                selectinload(Posts.likes),
                selectinload(Posts.poll)
                    .selectinload(Poll.options)
                    .selectinload(PollOption.votes)
            )
        )
        return result.scalars().all()


# Получение постов конкретного пользователя
async def get_my_posts(token: str) -> list[Posts]:
    user_id = decode_access_token(token)
    
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Posts).where(Posts.model_id==user_id).options(
                selectinload(Posts.media),
                selectinload(Posts.tags),
                selectinload(Posts.likes),
                selectinload(Posts.poll)
                    .selectinload(Poll.options)
                    .selectinload(PollOption.votes)
            )
        )
        
        return result.scalars().all()


# Получить пост по ID
async def get_post_by_id(post_id: int):
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Posts).where(Posts.id == post_id).options(
                selectinload(Posts.media),
                selectinload(Posts.tags),
                selectinload(Posts.likes),
                selectinload(Posts.poll)
                    .selectinload(Poll.options)
                    .selectinload(PollOption.votes)
            )
        )
        return result.scalars().first()


# Получить посты по тегу
async def get_posts_by_tag(tag_id: int):
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Posts).join(Posts.tags).where(Posts.tags.any(id=tag_id)).options(
                selectinload(Posts.media),
                selectinload(Posts.tags),
                selectinload(Posts.likes),
                selectinload(Posts.poll)
                    .selectinload(Poll.options)
                    .selectinload(PollOption.votes)
            )
        )
        return result.scalars().all()
    

# Получить теги пользователя
async def get_user_tags(user_id: int) -> List[Tags]:
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Tags).where(Tags.user_id == user_id))
        return result.scalars().all()


# Получить тег по ID
async def get_tag_by_id(tag_id: int) -> Tags:
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Tags).where(Tags.id == tag_id))
        tag = result.scalar_one_or_none()
        if not tag:
            raise HTTPException(status_code=404, detail="Тег не найден")
        return tag


# Получить количество лайков поста
async def get_post_likes_count(post_id: int) -> int:
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(func.count()).where(Likes.post_id == post_id)
        )
        return result.scalar()


# Проверить, лайкнул ли пользователь пост
async def is_post_liked_by_user(post_id: int, user_id: int) -> bool:
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Likes).where(
                and_(Likes.post_id == post_id, Likes.user_id == user_id)
            )
        )
        return result.scalar_one_or_none() is not None


# Получить всех пользователей, лайкнувших пост
async def get_post_likes(post_id: int) -> List[Likes]:
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Likes).where(Likes.post_id == post_id))
        return result.scalars().all()
