from pydantic import BaseModel, validator
from urllib.parse import urlparse
from typing import Optional, List



class ProfileResponse(BaseModel):
    id: int
    name: str
    username: Optional[str] = None
    description: str
    is_verify: bool
    youtube_url: Optional[str] = None
    instagram_url: Optional[str] = None
    tiktok_url: Optional[str] = None
    OFTV_url: Optional[str] = None

    class Config:
        from_attributes = True
        orm_mode = True


class ProfileUpdate(BaseModel):
    name: Optional[str] = None
    username: Optional[str] = None
    description: Optional[str] = None
    youtube_url: Optional[str] = None
    instagram_url: Optional[str] = None
    tiktok_url: Optional[str] = None
    OFTV_url: Optional[str] = None
   
    @validator('youtube_url')
    def validate_youtube_domain(cls, v):
        allowed_domains = ['youtube.com']
        domain = urlparse(str(v)).hostname
        
        if domain not in allowed_domains:
            raise ValueError(f'Domain {domain} is not allowed. Allowed domains: {allowed_domains}')
        return v
    

    @validator('instagram_url')
    def validate_instagram_domain(cls, v):
        allowed_domains = ['instagram.com']
        domain = urlparse(str(v)).hostname
        
        if domain not in allowed_domains:
            raise ValueError(f'Domain {domain} is not allowed. Allowed domains: {allowed_domains}')
        return v
    
    @validator('tiktok_url')
    def validate_tiktok_domain(cls, v):
        allowed_domains = ['tiktok.com']
        domain = urlparse(str(v)).hostname
        
        if domain not in allowed_domains:
            raise ValueError(f'Domain {domain} is not allowed. Allowed domains: {allowed_domains}')
        return v
    
    @validator('OFTV_url')
    def validate_oftv_domain(cls, v):
        allowed_domains = ['of.tv']
        domain = urlparse(str(v)).hostname
        
        if domain not in allowed_domains:
            raise ValueError(f'Domain {domain} is not allowed. Allowed domains: {allowed_domains}')
        return v

class UsersListResponse(BaseModel):
  
    users: List[ProfileResponse]
    total: int