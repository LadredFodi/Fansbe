from sqlalchemy.future import select

from db.db import AsyncSessionLocal
from db.models import Posts


# Выбор всех постов
async def get_all_posts():
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Posts)
        )
        return result.scalars().all()
