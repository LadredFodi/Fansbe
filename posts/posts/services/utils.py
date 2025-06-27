from sqlalchemy.exc import IntegrityError
from fastapi import UploadFile
from typing import Dict, List
import jwt
import logging
import os
import uuid

from db.db import AsyncSessionLocal
from db.models import Posts, Media
from schemas.posts import Post
from config.settings import settings

logging.basicConfig(level=logging.INFO)


# Получение id из токена
def decode_access_token(token: str) -> int:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        return payload['id']
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


# Сохранение файлов
async def upload_files(uploaded_files: List[UploadFile]) -> List[Dict]:

    os.makedirs(settings.MEDIA_DIR, exist_ok=True)
    
    list_files = []
    for uploaded_file in uploaded_files:
        
        file = uploaded_file.file
        original_filename = uploaded_file.filename
        
        file_extension = ""
        if original_filename and "." in original_filename:
            file_extension = original_filename.split(".")[-1]
        
        unique_filename = f"{uuid.uuid4()}.{file_extension}" if file_extension else str(uuid.uuid4())
        
        with open(f'{settings.MEDIA_DIR}/{unique_filename}', 'wb') as f:
            f.write(file.read())

        list_files.append({
            f'saved_path': f'{settings.MEDIA_DIR}/{unique_filename}',
            "type": uploaded_file.content_type.split('/')[0]
        })
            
    return list_files


# Создать пост
async def create_post(post: Post, uploaded_files: List[UploadFile], token: str) -> bool:
    list_file_paths = await upload_files(uploaded_files)
    
    async with AsyncSessionLocal() as db:
        try:
            post = Posts(
            model_id=decode_access_token(token),
            description=post.description,
            is_closed=post.is_closed,
            is_vip=post.is_vip,
            price=post.price
            )
            db.add(post)
            await db.flush()
            
            for file_info in list_file_paths:
                media = Media(
                    post_id=post.id,
                    type=file_info.get('type'),
                    url=file_info['saved_path']
                )
                db.add(media)
                
            await db.commit()
            
            return True
        except IntegrityError as e:
            return False
        
