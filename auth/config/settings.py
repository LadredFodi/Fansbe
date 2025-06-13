from pydantic_settings import BaseSettings
import os
import base64


# Настройки приложения
class Settings(BaseSettings):
    SECRET_KEY: str
    REFRESH_TOKEN_SECRET_KEY: str

    GOOGLE_CLIENT_ID: str
    GOOGLE_CLIENT_SECRET: str
    X_CLIENT_ID: str
    X_CLIENT_SECRET: str
    
    OAUTH_REFRESH_TOKEN_EXPIRE_DAYS: int = 30
    OAUTH_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    JWT_ALGORITHM: str

    DATABASE_URL: str

    EMAIL_SENDER: str
    EMAIL_PASSWORD: str

    REDIRECT_URL: str

    VERIFICATION_CODES_KEY: str = base64.b64encode(os.urandom(32)).decode()

    class Config:
        env_file = ".env"


settings = Settings()
