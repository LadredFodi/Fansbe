from sqlalchemy.exc import IntegrityError

from db.db import AsyncSessionLocal
from db.models import Posts
from schemas.posts import Post


# Создать пост
async def create_post(post: Post) -> bool:
    async with AsyncSessionLocal() as db:
        try:
            post = Posts(
            model_id=post.model_id,
            media_url=str(post.media_url),
            caption=post.caption,
            is_locked=post.is_locked,
            locked_type=post.locked_type,
            scheduled_at=post.scheduled_at,
            is_mass_message=post.is_mass_message,
            is_public=post.is_public,
            )
            db.add(post)
            await db.commit()
            return True
        except IntegrityError as e:
            return False