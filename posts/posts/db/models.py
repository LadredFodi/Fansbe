from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Float, ForeignKey, Table
from sqlalchemy.orm import relationship

from db.db import Base    

# Таблица связи между постами и тегами (many-to-many)
post_tags = Table(
    'post_tags',
    Base.metadata,
    Column('post_id', Integer, ForeignKey('posts.id'), primary_key=True),
    Column('tag_id', Integer, ForeignKey('tags.id'), primary_key=True)
)

class Posts(Base):
    __tablename__ = "posts"
    id = Column(Integer, primary_key=True, index=True)
    model_id = Column(Integer)
    media = relationship('Media', back_populates="post")
    description = Column(String)
    is_closed = Column(Boolean, default=False)
    is_vip = Column(Boolean, default=False)
    price = Column(Float)
    
    # Связь с тегами
    tags = relationship('Tags', secondary=post_tags, back_populates='posts')
    
    # Связь с лайками
    likes = relationship('Likes', back_populates='post', cascade='all, delete-orphan')

    scheduled_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class Media(Base):
    __tablename__ = 'media'

    id = Column(Integer, primary_key=True, index=True)
    
    post_id = Column(Integer, ForeignKey("posts.id"))
    post = relationship("Posts", back_populates="media")

    type = Column(String)
    url = Column(String)


class Tags(Base):
    __tablename__ = 'tags'
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    user_id = Column(Integer, index=True)  # ID пользователя, создавшего тег
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    
    # Связь с постами
    posts = relationship('Posts', secondary=post_tags, back_populates='tags')


class Likes(Base):
    __tablename__ = 'likes'
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True)  # ID пользователя, поставившего лайк
    post_id = Column(Integer, ForeignKey('posts.id'), index=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    
    # Связь с постом
    post = relationship('Posts', back_populates='likes')