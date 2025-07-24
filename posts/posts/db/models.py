from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Float, ForeignKey, Table, Enum, Text
from sqlalchemy.orm import relationship
import enum

from db.db import Base    

# Таблица связи между постами и тегами (many-to-many)
post_tags = Table(
    'post_tags',
    Base.metadata,
    Column('post_id', Integer, ForeignKey('posts.id'), primary_key=True),
    Column('tag_id', Integer, ForeignKey('tags.id'), primary_key=True)
)

class PostTypeEnum(enum.Enum):
    regular = "regular"
    poll = "poll"

class Posts(Base):
    __tablename__ = "posts"
    id = Column(Integer, primary_key=True, index=True)
    model_id = Column(Integer)
    media = relationship('Media', back_populates="post")
    description = Column(String)
    is_closed = Column(Boolean, default=False)
    is_vip = Column(Boolean, default=False)
    price = Column(Float)
    type = Column(Enum(PostTypeEnum), default=PostTypeEnum.regular, nullable=False)
    
    # Связь с тегами
    tags = relationship('Tags', secondary=post_tags, back_populates='posts')
    
    # Связь с лайками
    likes = relationship('Likes', back_populates='post', cascade='all, delete-orphan')

    scheduled_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    # Связь с опросом (если есть)
    poll = relationship('Poll', back_populates='post', uselist=False)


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


class Poll(Base):
    __tablename__ = 'polls'
    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey('posts.id'), unique=True)
    post = relationship('Posts', back_populates='poll')
    options = relationship('PollOption', back_populates='poll', cascade='all, delete-orphan')

class PollOption(Base):
    __tablename__ = 'poll_options'
    id = Column(Integer, primary_key=True, index=True)
    poll_id = Column(Integer, ForeignKey('polls.id'))
    poll = relationship('Poll', back_populates='options')
    text = Column(Text, nullable=False)
    votes = relationship('PollVote', back_populates='option', cascade='all, delete-orphan')

class PollVote(Base):
    __tablename__ = 'poll_votes'
    id = Column(Integer, primary_key=True, index=True)
    option_id = Column(Integer, ForeignKey('poll_options.id'))
    user_id = Column(Integer, index=True)
    option = relationship('PollOption', back_populates='votes')