import os
import uuid
import jwt
from datetime import datetime, timezone, timedelta
from typing import Optional
from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from config.settings import settings
from db.models import Stories, StoryViews


def decode_access_token(token: str) -> Optional[int]:
    """Декодирование JWT токена и извлечение user_id"""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        return payload.get('id')
    except jwt.PyJWTError:
        return None


async def save_media_file(uploaded_file: UploadFile, user_id: int) -> tuple[str, str]:
    """Сохранение медиафайла и возврат URL и типа"""
    # Создаем уникальное имя файла
    file_extension = os.path.splitext(uploaded_file.filename)[1]
    unique_filename = f"{uuid.uuid4()}{file_extension}"
    
    # Определяем тип медиа
    media_type = "image" if uploaded_file.content_type.startswith("image/") else "video"
    
    # Создаем директорию если не существует
    os.makedirs(settings.MEDIA_DIR, exist_ok=True)
    
    # Сохраняем файл
    file_path = os.path.join(settings.MEDIA_DIR, unique_filename)
    with open(file_path, "wb") as buffer:
        content = await uploaded_file.read()
        buffer.write(content)
    
    # Возвращаем относительный URL и тип
    media_url = f"/stories/media/{unique_filename}"
    return media_url, media_type


async def create_story(
    db: AsyncSession, 
    user_id: int, 
    media_url: str, 
    media_type: str, 
    caption: Optional[str] = None
) -> Stories:
    """Создание новой истории"""
    # Время истечения (24 часа от текущего времени)
    expires_at = datetime.now(timezone.utc) + timedelta(hours=settings.STORIES_EXPIRE_HOURS)
    
    story = Stories(
        user_id=user_id,
        media_url=media_url,
        media_type=media_type,
        caption=caption,
        expires_at=expires_at
    )
    
    db.add(story)
    await db.commit()
    await db.refresh(story)
    
    return story


async def get_story_by_id(db: AsyncSession, story_id: int) -> Optional[Stories]:
    """Получение истории по ID"""
    result = await db.execute(select(Stories).where(Stories.id == story_id))
    return result.scalar_one_or_none()


async def get_user_stories(db: AsyncSession, user_id: int, include_hidden: bool = False) -> list[Stories]:
    """Получение историй пользователя"""
    query = select(Stories).where(Stories.user_id == user_id)
    
    if not include_hidden:
        query = query.where(Stories.is_hidden == False)
    
    query = query.order_by(Stories.created_at.desc())
    result = await db.execute(query)
    return result.scalars().all()


async def get_active_stories(db: AsyncSession, current_user_id: Optional[int] = None) -> list[Stories]:
    """Получение активных историй (не истекших и не скрытых)"""
    now = datetime.now(timezone.utc)
    
    query = select(Stories).where(
        Stories.is_active == True,
        Stories.is_hidden == False,
        Stories.expires_at > now
    ).order_by(Stories.created_at.desc())
    
    result = await db.execute(query)
    stories = result.scalars().all()
    
    # Если есть текущий пользователь, добавляем информацию о просмотрах
    if current_user_id:
        for story in stories:
            await add_view_info(db, story, current_user_id)
    
    return stories


async def add_view_info(db: AsyncSession, story: Stories, viewer_id: int):
    """Добавление информации о просмотрах к истории"""
    # Подсчет общего количества просмотров
    views_count_result = await db.execute(
        select(func.count(StoryViews.id)).where(StoryViews.story_id == story.id)
    )
    story.views_count = views_count_result.scalar()
    
    # Проверка, просмотрел ли текущий пользователь
    viewed_result = await db.execute(
        select(StoryViews).where(
            StoryViews.story_id == story.id,
            StoryViews.viewer_id == viewer_id
        )
    )
    story.is_viewed = viewed_result.scalar_one_or_none() is not None


async def mark_story_as_viewed(db: AsyncSession, story_id: int, viewer_id: int) -> bool:
    """Отметить историю как просмотренную"""
    # Проверяем, не просматривал ли уже пользователь эту историю
    existing_view = await db.execute(
        select(StoryViews).where(
            StoryViews.story_id == story_id,
            StoryViews.viewer_id == viewer_id
        )
    )
    
    if existing_view.scalar_one_or_none():
        return True  # Уже просмотрено
    
    # Создаем новую запись о просмотре
    view = StoryViews(
        story_id=story_id,
        viewer_id=viewer_id
    )
    
    db.add(view)
    await db.commit()
    
    return True


async def hide_story(db: AsyncSession, story_id: int, user_id: int) -> bool:
    """Скрыть историю (не удалять)"""
    story = await get_story_by_id(db, story_id)
    if not story or story.user_id != user_id:
        return False
    
    story.is_hidden = True
    await db.commit()
    return True


async def unhide_story(db: AsyncSession, story_id: int, user_id: int) -> bool:
    """Показать скрытую историю"""
    story = await get_story_by_id(db, story_id)
    if not story or story.user_id != user_id:
        return False
    
    story.is_hidden = False
    await db.commit()
    return True


async def get_story_stats(db: AsyncSession, user_id: int) -> dict:
    """Получение статистики историй пользователя"""
    # Общее количество историй
    total_stories_result = await db.execute(
        select(func.count(Stories.id)).where(Stories.user_id == user_id)
    )
    total_stories = total_stories_result.scalar()
    
    # Активные истории
    active_stories_result = await db.execute(
        select(func.count(Stories.id)).where(
            Stories.user_id == user_id,
            Stories.is_active == True,
            Stories.is_hidden == False
        )
    )
    active_stories = active_stories_result.scalar()
    
    # Скрытые истории
    hidden_stories_result = await db.execute(
        select(func.count(Stories.id)).where(
            Stories.user_id == user_id,
            Stories.is_hidden == True
        )
    )
    hidden_stories = hidden_stories_result.scalar()
    
    # Общее количество просмотров
    total_views_result = await db.execute(
        select(func.count(StoryViews.id)).join(Stories).where(Stories.user_id == user_id)
    )
    total_views = total_views_result.scalar()
    
    return {
        "total_stories": total_stories,
        "active_stories": active_stories,
        "hidden_stories": hidden_stories,
        "total_views": total_views
    }


async def cleanup_expired_stories(db: AsyncSession):
    """Очистка истекших историй (делает их неактивными)"""
    now = datetime.now(timezone.utc)
    
    # Находим истекшие истории
    expired_stories_result = await db.execute(
        select(Stories).where(
            Stories.expires_at <= now,
            Stories.is_active == True
        )
    )
    expired_stories = expired_stories_result.scalars().all()
    
    # Делаем их неактивными
    for story in expired_stories:
        story.is_active = False
    
    await db.commit()
    return len(expired_stories) 