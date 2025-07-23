from sqlalchemy.exc import IntegrityError
from sqlalchemy import select, and_
from fastapi import UploadFile, HTTPException
from typing import Dict, List
import jwt
import logging
import os
import uuid

from db.db import AsyncSessionLocal
from db.models import Posts, Media, Tags, Likes, post_tags
from schemas.posts import Post, TagCreate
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


# Создать тег
async def create_tag(tag_data: TagCreate, user_id: int) -> Tags:
    async with AsyncSessionLocal() as db:
        try:
            # Проверяем, существует ли уже такой тег у данного пользователя
            existing_tag = await db.execute(
                select(Tags).where(
                    (Tags.name == tag_data.name) & 
                    (Tags.user_id == user_id)
                )
            )
            existing_tag = existing_tag.scalar_one_or_none()
            
            if existing_tag:
                raise HTTPException(status_code=400, detail=f"Тег '{tag_data.name}' уже существует у вас")
            
            tag = Tags(name=tag_data.name, user_id=user_id)
            db.add(tag)
            await db.commit()
            await db.refresh(tag)
            return tag
        except IntegrityError:
            raise HTTPException(status_code=400, detail="Ошибка при создании тега")


# Создать пост
async def create_post(post: Post, uploaded_files: List[UploadFile], user_id: int) -> bool:
    list_file_paths = await upload_files(uploaded_files)
    
    async with AsyncSessionLocal() as db:
        try:
            new_post = Posts(
                model_id=user_id,
                description=post.description,
                is_closed=post.is_closed,
                is_vip=post.is_vip,
                price=post.price
            )
            db.add(new_post)
            await db.flush()
            
            for file_info in list_file_paths:
                media = Media(
                    post_id=new_post.id,
                    type=file_info.get('type'),
                    url=file_info['saved_path']
                )
                db.add(media)
            
            # Добавляем теги, если они указаны
            if post.tag_ids:
                logging.info(f"Создание поста: user_id={user_id}, tag_ids={post.tag_ids}")
                
                # Сначала проверяем все теги
                valid_tags = []
                for tag_id in post.tag_ids:
                    tag_result = await db.execute(
                        select(Tags).where(
                            (Tags.id == tag_id) & 
                            (Tags.user_id == user_id)
                        )
                    )
                    tag = tag_result.scalar_one_or_none()
                    logging.info(f"Поиск тега: tag_id={tag_id}, user_id={user_id}, найден={tag is not None}")
                    if tag:
                        valid_tags.append(tag)
                    else:
                        # Если тег не найден или не принадлежит пользователю
                        await db.rollback()
                        logging.error(f"Тег с ID {tag_id} не найден для пользователя {user_id}")
                        raise HTTPException(
                            status_code=400, 
                            detail=f"Тег с ID {tag_id} не найден или не принадлежит вам"
                        )
                
                # Если все теги валидны, добавляем их к посту через промежуточную таблицу
                for tag in valid_tags:
                    await db.execute(
                        post_tags.insert().values(
                            post_id=new_post.id,
                            tag_id=tag.id
                        )
                    )
                logging.info(f"Добавлено тегов к посту: {len(valid_tags)}")
                
            await db.commit()
            return True
        except IntegrityError as e:
            await db.rollback()
            return False
        

# Поставить лайк посту
async def like_post(post_id: int, user_id: int) -> bool:
    async with AsyncSessionLocal() as db:
        try:
            logging.info(f"Ищем пост {post_id}")
            post_result = await db.execute(select(Posts).where(Posts.id == post_id))
            post = post_result.scalar_one_or_none()
            
            if not post:
                raise HTTPException(status_code=404, detail="Пост не найден")
            
            existing_like = await db.execute(
                select(Likes).where(
                    and_(Likes.post_id == post_id, Likes.user_id == user_id)
                )
            )
            existing_like = existing_like.scalar_one_or_none()
            
            if existing_like:
                raise HTTPException(status_code=400, detail="Вы уже лайкнули этот пост")
            
            like = Likes(user_id=user_id, post_id=post_id)
            db.add(like)
            await db.commit()
            return True
        except IntegrityError:
            await db.rollback()
            raise HTTPException(status_code=400, detail="Ошибка при создании лайка")


# Убрать лайк с поста
async def unlike_post(post_id: int, user_id: int) -> bool:
    async with AsyncSessionLocal() as db:
        try:
            existing_like = await db.execute(
                select(Likes).where(
                    and_(Likes.post_id == post_id, Likes.user_id == user_id)
                )
            )
            like = existing_like.scalar_one_or_none()
            
            if not like:
                raise HTTPException(status_code=404, detail="Лайк не найден")
            
            await db.delete(like)
            await db.commit()
            return True
        except IntegrityError:
            await db.rollback()
            raise HTTPException(status_code=400, detail="Ошибка при удалении лайка")


# Форматирует данные поста с информацией о лайках
async def format_post_data(post, current_user_id=None):
    likes_count = len(post.likes) if post.likes else 0
    is_liked = False
    
    if current_user_id and post.likes:
        is_liked = any(like.user_id == current_user_id for like in post.likes)
    
    return {
        'id': post.id,
        'description': post.description,
        'media': [{'url': f'/posts/media/{os.path.basename(media.url)}', 'type': media.type} for media in post.media],
        'price': post.price,
        'is_closed': post.is_closed,
        'is_vip': post.is_vip,
        'tags': [{'id': tag.id, 'name': tag.name} for tag in post.tags],
        'likes_count': likes_count,
        'is_liked': is_liked,
        'created_at': post.created_at.isoformat() if post.created_at else None,
    }