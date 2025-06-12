from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.future import select

from auth.db.db import AsyncSessionLocal
from auth.db.models import User
from auth.services.utils import decode_access_token


# Найти пользователя по username
async def get_user_by_username(username: str):
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(User).filter(User.username == username)
        )
        return result.scalar_one_or_none()


# Найти пользователя по email
async def get_user_by_email(email: str):
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(User).filter(User.email == email)
        )
        return result.scalar_one_or_none()


# Получить текущего пользователя из токена
async def get_current_user(token: str = Depends(OAuth2PasswordBearer(tokenUrl="/token"))):
    payload = decode_access_token(token)
    if not payload or "sub" not in payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail="Could not validate credentials"
        )
    
    user = await get_user_by_username(payload["sub"])
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail="User not found"
        )
    return user
