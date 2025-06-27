from typing import List
from fastapi import APIRouter, UploadFile, HTTPException, Depends
from fastapi.responses import JSONResponse, FileResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import os

from schemas.posts import Post
from services.selectors import get_all_posts, get_my_posts
from services.utils import create_post
from config.settings import settings

router = APIRouter()
security = HTTPBearer()

@router.get('/get-posts')
async def get_posts():
    posts = await get_all_posts()
    posts_data = [{
        'description': post.description,
        'media': [{'url': f'/posts/media/{os.path.basename(media.url)}', 'type': media.type} for media in post.media],
        'price': post.price,
        'is_closed': post.is_closed,
        'is_vip': post.is_vip,
        'created_at': post.created_at.isoformat() if post.created_at else None,
        } for post in posts]

    return JSONResponse({"posts": posts_data})


@router.get('/my-posts')
async def my_posts(token: HTTPAuthorizationCredentials = Depends(security)):
    posts = await get_my_posts(token)
    my_posts = [{
        'description': post.description,
        'media': [{'url': f'/posts/media/{os.path.basename(media.url)}', 'type': media.type} for media in post.media],
        'price': post.price,
        'is_closed': post.is_closed,
        'is_vip': post.is_vip,
        'created_at': post.created_at.isoformat() if post.created_at else None,
        } for post in posts]

    return JSONResponse({"posts": my_posts})


@router.post('/create-new-post')
async def new_post(request: Post, 
                   uploaded_files:List[UploadFile], 
                   token: HTTPAuthorizationCredentials = Depends(security)):
    if await create_post(request, uploaded_files, token):
        return JSONResponse({"message": "Пост успешно создан"}, status_code=201)
    return JSONResponse({"message": "Ошибка создания поста"}, status_code=400)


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
