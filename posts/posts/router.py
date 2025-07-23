from typing import List
from fastapi import APIRouter, UploadFile, HTTPException, Depends
from fastapi.responses import JSONResponse, FileResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import os

from schemas.posts import Post, TagCreate, TagResponse, LikeResponse

from services.selectors import (
    get_all_posts, get_my_posts, get_posts_by_tag, get_post_likes_count,
    get_post_likes, get_user_tags, get_tag_by_id
    )

from services.utils import (
    create_post, create_tag, decode_access_token,
    like_post, unlike_post, format_post_data
)
from config.settings import settings

router = APIRouter()
security = HTTPBearer()


# Вообще все посты
@router.get('/all')
async def get_posts(token: HTTPAuthorizationCredentials = Depends(security)):
    posts = await get_all_posts()
    current_user_id = decode_access_token(token.credentials) if token else None
    posts_data = [await format_post_data(post, current_user_id) for post in posts]
    return JSONResponse({"posts": posts_data})


# Получить мои посты
@router.get('/my')
async def my_posts(token: HTTPAuthorizationCredentials = Depends(security)):
    posts = await get_my_posts(token.credentials)
    current_user_id = decode_access_token(token.credentials)
    my_posts_data = [await format_post_data(post, current_user_id) for post in posts]
    return JSONResponse({"posts": my_posts_data})


# Создать новый пост
@router.post('/new')
async def new_post(request: Post, 
                   uploaded_files:List[UploadFile], 
                   token: HTTPAuthorizationCredentials = Depends(security)):
    user_id = decode_access_token(token.credentials)
    if await create_post(request, uploaded_files, user_id):
        return JSONResponse({"message": "Пост успешно создан"}, status_code=201)
    return JSONResponse({"message": "Ошибка создания поста"}, status_code=400)


# Создать новый тег
@router.post('/tags', response_model=TagResponse)
async def create_new_tag(
    tag_data: TagCreate,
    token: HTTPAuthorizationCredentials = Depends(security)
):
    user_id = decode_access_token(token.credentials)
    tag = await create_tag(tag_data, user_id)
    return TagResponse.from_orm(tag)


# Получить мои теги
@router.get('/tags/my', response_model=List[TagResponse])
async def get_my_tags(token: HTTPAuthorizationCredentials = Depends(security)):
    user_id = decode_access_token(token.credentials)
    tags = await get_user_tags(user_id)
    return [TagResponse.from_orm(tag) for tag in tags]


# Получить тег по ID
@router.get('/tags/{tag_id}', response_model=TagResponse)
async def get_tag(tag_id: int):
    tag = await get_tag_by_id(tag_id)
    return TagResponse.from_orm(tag)


# Получить посты по тегу
@router.get('/tags/{tag_id}/posts')
async def get_posts_by_tag_endpoint(
    tag_id: int,
    token: HTTPAuthorizationCredentials = Depends(security)
):
    posts = await get_posts_by_tag(tag_id)
    current_user_id = decode_access_token(token.credentials) if token else None
    posts_data = [await format_post_data(post, current_user_id) for post in posts]
    return JSONResponse({"posts": posts_data})


# Получить теги пользователя по user_id
@router.get('tags/users/{user_id}', response_model=List[TagResponse])
async def get_user_tags_by_id(user_id: int):
    tags = await get_user_tags(user_id)
    return [TagResponse.from_orm(tag) for tag in tags]


# Лайкнуть пост
@router.post('/like/{post_id}')
async def like_post_endpoint(
    post_id: int,
    token: HTTPAuthorizationCredentials = Depends(security)
):
    user_id = decode_access_token(token.credentials)
    success = await like_post(post_id, user_id)
    if success:
        return JSONResponse({"message": "Пост лайкнут"}, status_code=200)
    return JSONResponse({"message": "Ошибка при лайке"}, status_code=400)


# Убрать лайк с поста
@router.delete('/unlike/{post_id}')
async def unlike_post_endpoint(
    post_id: int,
    token: HTTPAuthorizationCredentials = Depends(security)
):
    user_id = decode_access_token(token.credentials)
    success = await unlike_post(post_id, user_id)
    if success:
        return JSONResponse({"message": "Лайк убран"}, status_code=200)
    return JSONResponse({"message": "Ошибка при удалении лайка"}, status_code=400)


# Получить количество лайков поста
@router.get('/likes/{post_id}/count')
async def get_likes_count(post_id: int):
    count = await get_post_likes_count(post_id)
    return JSONResponse({"likes_count": count})


# Получить список пользователей, лайкнувших пост
@router.get('/likes/{post_id}', response_model=List[LikeResponse])
async def get_likes(post_id: int):
    likes = await get_post_likes(post_id)
    return [LikeResponse.from_orm(like) for like in likes]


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