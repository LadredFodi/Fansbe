from sqlalchemy import Column, Integer, String, Boolean

from db.db import Base    


class Profile(Base):
    __tablename__ = "profiles"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), default='')
    username = Column(String(50), unique=True, index=True, nullable=True)
    description = Column(String(250), default='')
    avatar_url = Column(String, nullable=True)
    is_verify = Column(Boolean, default=True)
    youtube_url = Column(String(250), default='', nullable=True)
    instagram_url = Column(String(250), default='', nullable=True)
    tiktok_url = Column(String(250), default='', nullable=True)
    OFTV_url = Column(String(250), default='', nullable=True)
   
   
