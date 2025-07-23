from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List, Optional
from db.models import Stories, StoryViews
from services.utils import add_view_info
from datetime import datetime, timezone


async def get_all_active_stories(db: AsyncSession, current_user_id: Optional[int] = None) -> List[Stories]:
    """Получение всех активных историй"""
    from services.utils import get_active_stories
    return await get_active_stories(db, current_user_id)


async def get_story_by_id(db: AsyncSession, story_id: int) -> Optional[Stories]:
    """Получение истории по ID"""
    result = await db.execute(select(Stories).where(Stories.id == story_id))
    return result.scalar_one_or_none()


async def get_user_stories(db: AsyncSession, user_id: int, include_hidden: bool = False) -> List[Stories]:
    """Получение историй пользователя"""
    from services.utils import get_user_stories
    return await get_user_stories(db, user_id, include_hidden)


async def get_story_views(db: AsyncSession, story_id: int) -> List[StoryViews]:
    """Получение просмотров истории"""
    result = await db.execute(
        select(StoryViews).where(StoryViews.story_id == story_id)
        .order_by(StoryViews.viewed_at.desc())
    )
    return result.scalars().all()


async def get_story_views_count(db: AsyncSession, story_id: int) -> int:
    """Получение количества просмотров истории"""
    result = await db.execute(
        select(func.count(StoryViews.id)).where(StoryViews.story_id == story_id)
    )
    return result.scalar()


async def get_user_story_stats(db: AsyncSession, user_id: int) -> dict:
    """Получение статистики историй пользователя"""
    from services.utils import get_story_stats
    return await get_story_stats(db, user_id)


async def get_stories_by_user_id(db: AsyncSession, user_id: int, current_user_id: Optional[int] = None) -> List[Stories]:
    """Получение историй конкретного пользователя"""
    now = datetime.now(timezone.utc)
    
    query = select(Stories).where(
        Stories.user_id == user_id,
        Stories.is_active == True,
        Stories.is_hidden == False,
        Stories.expires_at > now
    ).order_by(Stories.created_at.desc())
    
    result = await db.execute(query)
    stories = result.scalars().all()
    
    # Добавляем информацию о просмотрах если есть текущий пользователь
    if current_user_id:
        for story in stories:
            await add_view_info(db, story, current_user_id)
    
    return stories


async def get_recent_stories(db: AsyncSession, limit: int = 20, current_user_id: Optional[int] = None) -> List[Stories]:
    """Получение последних историй"""
    now = datetime.now(timezone.utc)
    
    query = select(Stories).where(
        Stories.is_active == True,
        Stories.is_hidden == False,
        Stories.expires_at > now
    ).order_by(Stories.created_at.desc()).limit(limit)
    
    result = await db.execute(query)
    stories = result.scalars().all()
    
    # Добавляем информацию о просмотрах если есть текущий пользователь
    if current_user_id:
        for story in stories:
            await add_view_info(db, story, current_user_id)
    
    return stories


async def search_stories_by_caption(db: AsyncSession, search_term: str, current_user_id: Optional[int] = None) -> List[Stories]:
    """Поиск историй по подписи"""
    now = datetime.now(timezone.utc)
    
    query = select(Stories).where(
        Stories.is_active == True,
        Stories.is_hidden == False,
        Stories.expires_at > now,
        Stories.caption.ilike(f"%{search_term}%")
    ).order_by(Stories.created_at.desc())
    
    result = await db.execute(query)
    stories = result.scalars().all()
    
    # Добавляем информацию о просмотрах если есть текущий пользователь
    if current_user_id:
        for story in stories:
            await add_view_info(db, story, current_user_id)
    
    return stories


async def get_popular_stories(db: AsyncSession, limit: int = 20, current_user_id: Optional[int] = None) -> List[Stories]:
    """Получение популярных историй (по количеству просмотров)"""
    now = datetime.now(timezone.utc)
    
    # Подзапрос для подсчета просмотров
    views_subquery = select(
        StoryViews.story_id,
        func.count(StoryViews.id).label('views_count')
    ).group_by(StoryViews.story_id).subquery()
    
    # Основной запрос с джойном
    query = select(Stories).outerjoin(
        views_subquery, Stories.id == views_subquery.c.story_id
    ).where(
        Stories.is_active == True,
        Stories.is_hidden == False,
        Stories.expires_at > now
    ).order_by(
        func.coalesce(views_subquery.c.views_count, 0).desc(),
        Stories.created_at.desc()
    ).limit(limit)
    
    result = await db.execute(query)
    stories = result.scalars().all()
    
    # Добавляем информацию о просмотрах если есть текущий пользователь
    if current_user_id:
        for story in stories:
            await add_view_info(db, story, current_user_id)
    
    return stories 