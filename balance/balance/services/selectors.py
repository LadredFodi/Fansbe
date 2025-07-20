from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from db.models import Balance


async def get_balance_by_user_id(db: AsyncSession, user_id: int) -> Balance:
    result = await db.execute(select(Balance).where(Balance.user_id == user_id))
    return result.scalar_one_or_none()
    


