import logging
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from db.db import get_db
from services.selectors import get_user_by_id, get_all_users
from services.utils import get_user_id_from_token, update_user_profile
from schemas.profile import ProfileResponse, ProfileUpdate, UsersListResponse

router = APIRouter()
security = HTTPBearer()

logger = logging.getLogger(__name__)


@router.get('/all-users', response_model=UsersListResponse)
async def get_users(
    db: AsyncSession = Depends(get_db)
):
   
    users = await get_all_users(db)
    
    return UsersListResponse(
        users=users,
        total=len(users),
    )


@router.get('/profile', response_model=ProfileResponse)
async def profile(
    user_id: Optional[int] = None,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncSession = Depends(get_db)
):
   
    target_user_id = user_id
    
    if target_user_id is None:
        if not credentials:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Требуется авторизация"
            )
        
        target_user_id = get_user_id_from_token(credentials.credentials)
    
    user_profile = await get_user_by_id(db, target_user_id)
    
    if not user_profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Профиль пользователя не найден"
        )
    
    return user_profile


@router.put('/profile/update', response_model=ProfileResponse)
async def update_profile(
    profile_data: ProfileUpdate,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
):

    user_id = get_user_id_from_token(credentials.credentials)
    
    existing_profile = await get_user_by_id(db, user_id)
    if not existing_profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Профиль пользователя не найден"
        )
    
    profile_dict = profile_data.dict(exclude_unset=True)
    updated_profile = await update_user_profile(db, user_id, profile_dict)
    
    if updated_profile is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Не удалось обновить профиль. Возможно, username уже занят"
        )
    
    logger.info(f"Профиль пользователя {user_id} обновлен")
    return updated_profile
