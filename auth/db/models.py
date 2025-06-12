from sqlalchemy import Column, Integer, String, Boolean

from .db import Base


# Модель пользователя
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=True)
    password = Column(String, nullable=False)
    email = Column(String, nullable=False, unique=True)
    avatar = Column(String, nullable=True)

