from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class StoryCreate(BaseModel):
    caption: Optional[str] = None


class StoryResponse(BaseModel):
    id: int
    user_id: int
    media_url: str
    media_type: str
    caption: Optional[str] = None
    is_active: bool
    is_hidden: bool
    created_at: datetime
    expires_at: datetime
    views_count: int = 0
    is_viewed: bool = False
    
    class Config:
        from_attributes = True


class StoryViewResponse(BaseModel):
    id: int
    story_id: int
    viewer_id: int
    viewed_at: datetime
    
    class Config:
        from_attributes = True


class StoriesListResponse(BaseModel):
    stories: List[StoryResponse]
    total: int


class StoryStatsResponse(BaseModel):
    total_stories: int
    active_stories: int
    hidden_stories: int
    total_views: int 