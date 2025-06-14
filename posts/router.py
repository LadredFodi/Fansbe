import logging
from fastapi import APIRouter
from fastapi.responses import JSONResponse

from schemas.posts import Post
from services.selectors import get_all_posts
from services.utils import create_post

router = APIRouter()

@router.get('/get-post')
async def get_posts():
    posts = await get_all_posts()
    posts_data = [{
        'id': post.id,
        'model_id': post.model_id,
        'media_url': post.media_url,
        'caption': post.caption,
        'is_locked': post.is_locked,
        'locked_type': post.locked_type,
        'scheduled_at': post.scheduled_at.isoformat() if post.scheduled_at else None,
        'is_mass_message': post.is_mass_message,
        'is_public': post.is_public,
        'created_at': post.created_at.isoformat() if post.created_at else None
    } for post in posts]

    return JSONResponse({"message": posts_data})


@router.post('/new-post')
async def new_post(request: Post):
    if await create_post(request):
        return JSONResponse({"message": "Пост успешно создан"}, status_code=201)
    return JSONResponse({"message": "Ошибка создания поста"}, status_code=400)