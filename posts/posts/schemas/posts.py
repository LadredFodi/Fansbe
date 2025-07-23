from pydantic import BaseModel, model_validator
from typing import List, Optional
import json


class TagCreate(BaseModel):
    name: str


class TagResponse(BaseModel):
    id: int
    name: str
    user_id: int
    
    class Config:
        from_attributes = True


class LikeResponse(BaseModel):
    id: int
    user_id: int
    post_id: int
    
    class Config:
        from_attributes = True


class Post(BaseModel):
    description: str
    is_closed: bool = False
    is_vip: bool = False
    price: float | None = None
    tag_ids: List[int] = []  # Список ID тегов для привязки к посту
    
    @model_validator(mode='before')
    @classmethod
    def validate_to_json(cls, value):
        if isinstance(value, str):
            return cls(**json.loads(value))
        return value

