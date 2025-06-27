from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from db.models import Profile


async def get_all_users(db: AsyncSession) -> List[Profile]:
    result = await db.execute(select(Profile))
    return result.scalars().all()


async def get_user_by_id(db: AsyncSession, user_id: int) -> Profile:
    result = await db.execute(select(Profile).where(Profile.id == user_id))
    return result.scalar_one_or_none()


async def get_user_by_username(db: AsyncSession, username: str) -> Profile:
    result = await db.execute(select(Profile).where(Profile.username == username))
    return result.scalar_one_or_none()

