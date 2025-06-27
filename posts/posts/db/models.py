from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Float, ForeignKey
from sqlalchemy.orm import relationship

from db.db import Base    

class Posts(Base):
    __tablename__ = "posts"
    id = Column(Integer, primary_key=True, index=True)
    model_id = Column(Integer)
    media = relationship('Media', back_populates="post")
    description = Column(String)
    is_closed = Column(Boolean, default=False)
    is_vip = Column(Boolean, default=False)
    price = Column(Float)

    scheduled_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class Media(Base):
    __tablename__ = 'media'

    id = Column(Integer, primary_key=True, index=True)
    
    post_id = Column(Integer, ForeignKey("posts.id"))
    post = relationship("Posts", back_populates="media")

    type = Column(String)
    url = Column(String)