from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime

from posts.db.db import Base    

class Posts(Base):
    __tablename__ = "posts"
    id = Column(Integer, primary_key=True, index=True)
    model_id = Column(Integer)
    media_url = Column(String)
    caption = Column(String)
    is_locked = Column(Boolean, default=False)
    locked_type = Column(Integer, default=0) # В будущем придумать какое id, какому типу будет принадлежать
    # 0 - полностью открытый

    scheduled_at = Column(DateTime, nullable=True)
    is_mass_message = Column(Boolean, nullable=True)
    is_public = Column(Boolean, nullable=True)

    created_at = Column(DateTime, default=datetime.now())
