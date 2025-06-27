from pydantic import BaseModel
from typing import Optional, List



class ProfileResponse(BaseModel):
    id: int
    name: str
    username: Optional[str] = None
    description: str
    is_verify: bool
    
    class Config:
        from_attributes = True
        orm_mode = True


class ProfileUpdate(BaseModel):
    name: Optional[str] = None
    username: Optional[str] = None
    description: Optional[str] = None


class UsersListResponse(BaseModel):
  
    users: List[ProfileResponse]
    total: int