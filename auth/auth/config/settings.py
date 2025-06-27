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
    
    OAUTH_REFRESH_TOKEN_EXPIRE_DAYS: str
    OAUTH_ACCESS_TOKEN_EXPIRE_MINUTES: str

    JWT_ALGORITHM: str
    JWT_EXPIRE_MINUTES: str
    JWT_REFRESH_DAYS: str

    DATABASE_URL: str

    EMAIL_SENDER: str
    EMAIL_PASSWORD: str

    REDIRECT_URL: str

    VERIFICATION_CODES_KEY: str = base64.b64encode(os.urandom(32)).decode()
    
    KAFKA_BOOTSTRAP_SERVERS: str
    KAFKA_USER_CREATED_TOPIC: str
    class Config:
        env_file = ".env"


settings = Settings()
