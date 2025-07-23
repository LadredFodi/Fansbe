from typing import List, Optional
from fastapi import APIRouter, UploadFile, HTTPException, Depends, Query, Form, File
from fastapi.responses import JSONResponse, FileResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
import os

from db.db import get_db
from schemas.stories import (
    StoryCreate, StoryResponse, StoriesListResponse, 
    StoryStatsResponse, StoryViewResponse
)
from services.selectors import (
    get_all_active_stories, get_story_by_id, get_user_stories,
    get_story_views, get_story_views_count, get_user_story_stats,
    get_stories_by_user_id, get_recent_stories, search_stories_by_caption,
    get_popular_stories
)
from services.utils import (
    decode_access_token, save_media_file, create_story,
    mark_story_as_viewed, hide_story, unhide_story, cleanup_expired_stories
)
from config.settings import settings

router = APIRouter()
security = HTTPBearer()


# ===== СТАТИЧЕСКИЕ МАРШРУТЫ (должны идти перед динамическими) =====

# Получить все активные истории
@router.get('/all', response_model=StoriesListResponse)
async def get_all_stories(
    db: AsyncSession = Depends(get_db),
    token: Optional[HTTPAuthorizationCredentials] = Depends(security)
):
    current_user_id = decode_access_token(token.credentials) if token else None
    stories = await get_all_active_stories(db, current_user_id)
    
    return StoriesListResponse(
        stories=[StoryResponse.from_orm(story) for story in stories],
        total=len(stories)
    )


# Получить мои истории
@router.get('/my', response_model=StoriesListResponse)
async def get_my_stories(
    include_hidden: bool = Query(False, description="Включить скрытые истории"),
    db: AsyncSession = Depends(get_db),
    token: HTTPAuthorizationCredentials = Depends(security)
):
    current_user_id = decode_access_token(token.credentials)
    stories = await get_user_stories(db, current_user_id, include_hidden)
    
    return StoriesListResponse(
        stories=[StoryResponse.from_orm(story) for story in stories],
        total=len(stories)
    )


# Получить статистику историй пользователя
@router.get('/stats', response_model=StoryStatsResponse)
async def get_story_stats_endpoint(
    db: AsyncSession = Depends(get_db),
    token: HTTPAuthorizationCredentials = Depends(security)
):
    current_user_id = decode_access_token(token.credentials)
    stats = await get_user_story_stats(db, current_user_id)
    
    return StoryStatsResponse(**stats)


# Создать новую историю
@router.post('/create', response_model=StoryResponse)
async def create_new_story(
    story_data: str = Form(...),  # Получаем как строку
    media_file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    token: HTTPAuthorizationCredentials = Depends(security)
):
    current_user_id = decode_access_token(token.credentials)
    
    # Проверяем тип файла
    if not media_file.content_type.startswith(('image/', 'video/')):
        raise HTTPException(status_code=400, detail="Поддерживаются только изображения и видео")
    
    # Парсим story_data из JSON строки
    import json
    try:
        story_data_dict = json.loads(story_data)
        caption = story_data_dict.get('caption')
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Неверный формат story_data")
    
    # Сохраняем файл
    media_url, media_type = await save_media_file(media_file, current_user_id)
    
    # Создаем историю
    story = await create_story(
        db=db,
        user_id=current_user_id,
        media_url=media_url,
        media_type=media_type,
        caption=caption
    )
    
    return StoryResponse.from_orm(story)


# Получить истории конкретного пользователя
@router.get('/user/{user_id}', response_model=StoriesListResponse)
async def get_user_stories_by_id(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    token: Optional[HTTPAuthorizationCredentials] = Depends(security)
):
    current_user_id = decode_access_token(token.credentials) if token else None
    stories = await get_stories_by_user_id(db, user_id, current_user_id)
    
    return StoriesListResponse(
        stories=[StoryResponse.from_orm(story) for story in stories],
        total=len(stories)
    )


# Получить историю по ID
@router.get('/{story_id}', response_model=StoryResponse)
async def get_story(
    story_id: int,
    db: AsyncSession = Depends(get_db),
    token: Optional[HTTPAuthorizationCredentials] = Depends(security)
):
    current_user_id = decode_access_token(token.credentials) if token else None
    story = await get_story_by_id(db, story_id)
    
    if not story:
        raise HTTPException(status_code=404, detail="История не найдена")
    
    # Если есть текущий пользователь, отмечаем как просмотренную
    if current_user_id and story.user_id != current_user_id:
        await mark_story_as_viewed(db, story_id, current_user_id)
    
    return StoryResponse.from_orm(story)


# Отметить историю как просмотренную
@router.post('/{story_id}/view')
async def view_story(
    story_id: int,
    db: AsyncSession = Depends(get_db),
    token: HTTPAuthorizationCredentials = Depends(security)
):
    current_user_id = decode_access_token(token.credentials)
    story = await get_story_by_id(db, story_id)
    
    if not story:
        raise HTTPException(status_code=404, detail="История не найдена")
    
    if story.user_id == current_user_id:
        raise HTTPException(status_code=400, detail="Нельзя просматривать свои истории")
    
    success = await mark_story_as_viewed(db, story_id, current_user_id)
    
    if success:
        return JSONResponse({"message": "История отмечена как просмотренная"})
    else:
        raise HTTPException(status_code=400, detail="Ошибка при отметке просмотра")


# Скрыть историю
@router.post('/{story_id}/hide')
async def hide_story_endpoint(
    story_id: int,
    db: AsyncSession = Depends(get_db),
    token: HTTPAuthorizationCredentials = Depends(security)
):
    current_user_id = decode_access_token(token.credentials)
    success = await hide_story(db, story_id, current_user_id)
    
    if success:
        return JSONResponse({"message": "История скрыта"})
    else:
        raise HTTPException(status_code=400, detail="Не удалось скрыть историю")


# Показать скрытую историю
@router.post('/{story_id}/unhide')
async def unhide_story_endpoint(
    story_id: int,
    db: AsyncSession = Depends(get_db),
    token: HTTPAuthorizationCredentials = Depends(security)
):
    current_user_id = decode_access_token(token.credentials)
    success = await unhide_story(db, story_id, current_user_id)
    
    if success:
        return JSONResponse({"message": "История показана"})
    else:
        raise HTTPException(status_code=400, detail="Не удалось показать историю")


# Получить просмотры истории
@router.get('/{story_id}/views', response_model=List[StoryViewResponse])
async def get_story_views_endpoint(
    story_id: int,
    db: AsyncSession = Depends(get_db),
    token: HTTPAuthorizationCredentials = Depends(security)
):
    current_user_id = decode_access_token(token.credentials)
    story = await get_story_by_id(db, story_id)
    
    if not story:
        raise HTTPException(status_code=404, detail="История не найдена")
    
    if story.user_id != current_user_id:
        raise HTTPException(status_code=403, detail="Нет доступа к просмотрам")
    
    views = await get_story_views(db, story_id)
    return [StoryViewResponse.from_orm(view) for view in views]


# Получить количество просмотров истории
@router.get('/{story_id}/views/count')
async def get_story_views_count_endpoint(
    story_id: int,
    db: AsyncSession = Depends(get_db)
):
    count = await get_story_views_count(db, story_id)
    return JSONResponse({"views_count": count})


# Получить медиафайл
@router.get('/media/{filename}')
async def get_media(filename: str):
    file_path = os.path.join(settings.MEDIA_DIR, filename)
    
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Файл не найден")
    
    file_extension = filename.split('.')[-1].lower()
    
    media_type_mapping = {
        'jpg': 'image/jpeg',
        'jpeg': 'image/jpeg',
        'png': 'image/png',
        'gif': 'image/gif',
        'webp': 'image/webp',
        'mp4': 'video/mp4',
        'avi': 'video/avi',
        'mov': 'video/quicktime',
        'webm': 'video/webm'
    }
    
    media_type = media_type_mapping.get(file_extension, 'application/octet-stream')
    
    return FileResponse(
        path=file_path,
        media_type=media_type,
        filename=filename
    ) 