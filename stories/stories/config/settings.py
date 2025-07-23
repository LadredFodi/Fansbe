from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    DATABASE_URL: str
    MEDIA_DIR: str = "/app/media"
    STORIES_EXPIRE_HOURS: int = 24
    
    class Config:
        env_file = ".env"


settings = Settings() 