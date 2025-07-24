from pydantic import BaseModel, model_validator
from typing import List, Optional, Any
import json
from enum import Enum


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


class PostTypeEnum(str, Enum):
    regular = "regular"
    poll = "poll"

class PollOptionCreate(BaseModel):
    text: str

class PollOptionResponse(BaseModel):
    id: int
    text: str
    votes: int = 0
    class Config:
        from_attributes = True

class PollCreate(BaseModel):
    options: List[PollOptionCreate]

class PollResponse(BaseModel):
    id: int
    options: List[PollOptionResponse]
    class Config:
        from_attributes = True

class PollVoteRequest(BaseModel):
    option_id: int

class PollVoteResponse(BaseModel):
    success: bool
    message: str
    results: Optional[PollResponse] = None

class Post(BaseModel):
    description: str
    is_closed: bool = False
    is_vip: bool = False
    price: float | None = None
    tag_ids: List[int] = []
    type: PostTypeEnum = PostTypeEnum.regular
    poll: PollCreate | None = None
    @model_validator(mode='before')
    @classmethod
    def validate_to_json(cls, value):
        if isinstance(value, str):
            return cls(**json.loads(value))
        return value

