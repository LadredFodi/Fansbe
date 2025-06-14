from pydantic import BaseModel, HttpUrl
from datetime import datetime

class Post(BaseModel):

    model_id: int
    media_url: HttpUrl
    caption: str
    is_locked: bool
    locked_type: int = 0
    scheduled_at: datetime
    is_mass_message: bool
    is_public: bool
