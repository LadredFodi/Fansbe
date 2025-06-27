from sqlalchemy.ext.asyncio import AsyncSession
import jwt
from fastapi import HTTPException, status
from typing import Optional
from sqlalchemy import update

from .selectors import get_user_by_id, get_user_by_username
from db.models import Profile
from config.settings import settings


# Создаем профиль пользователя
async def create_user_profile(db: AsyncSession, user_id: int) -> Profile:

    existing_user = await get_user_by_id(db, user_id)
    if existing_user:
        return existing_user
    
    new_user = Profile(
        id=user_id,
        name='',
        username=None,
        description='',
        is_verify=True
    )
    
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    
    return new_user


# Декодируем JWT
def decode_jwt_token(token: str) -> Optional[dict]:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Токен истек"
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный токен"
        )


# Получаем id из токена
def get_user_id_from_token(token: str) -> int:
    payload = decode_jwt_token(token)
    user_id = payload.get("id")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Не удалось извлечь user_id из токена"
        )
    return int(user_id)


# Обновляем профиль пользователя
async def update_user_profile(
    db: AsyncSession, 
    user_id: int, 
    profile_data: dict
) -> Optional[Profile]:
    
    update_data = {k: v for k, v in profile_data.items() if v is not None}
    
    if not update_data:
       
        return await get_user_by_id(db, user_id)
    
    if 'username' in update_data:
        existing_user = await get_user_by_username(db, update_data['username'])
        if existing_user and existing_user.id != user_id:
            return None
    
    await db.execute(
        update(Profile)
        .where(Profile.id == user_id)
        .values(**update_data)
    )
    await db.commit()
    
    return await get_user_by_id(db, user_id)