from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class Follows(Base):
    __tablename__ = 'Follows'
    
    id = Column(Integer, primary_key=True, index=True)
    follower_id = Column(Integer)
    target_id = Column(Integer)
    
    
    
class Subscribers(Base):
    __tablename__ = 'Subscribers'
    
    id = Column(Integer, primary_key=True, index=True)
    subscriber_id = Column(Integer)
    target_id = Column(Integer)
    subscribe_type = Column(String)