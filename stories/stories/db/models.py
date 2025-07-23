from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from db.db import Base


class Stories(Base):
    __tablename__ = "stories"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True, nullable=False)
    media_url = Column(String, nullable=False)
    media_type = Column(String, nullable=False)  # image, video
    caption = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)  # Показывать ли историю
    is_hidden = Column(Boolean, default=False)  # Скрыта ли история
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    expires_at = Column(DateTime(timezone=True), nullable=False)  # Время истечения (24 часа)
    
    # Связь с просмотрами
    views = relationship('StoryViews', back_populates='story', cascade='all, delete-orphan')


class StoryViews(Base):
    __tablename__ = "story_views"
    
    id = Column(Integer, primary_key=True, index=True)
    story_id = Column(Integer, ForeignKey('stories.id'), index=True)
    viewer_id = Column(Integer, index=True)  # ID пользователя, который просмотрел
    viewed_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    
    # Связь с историей
    story = relationship('Stories', back_populates='views') 