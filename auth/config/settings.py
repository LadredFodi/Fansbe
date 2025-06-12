from pydantic_settings import BaseSettings


# Настройки приложения
class Settings(BaseSettings):
    SECRET_KEY: str

    GOOGLE_CLIENT_ID: str
    GOOGLE_CLIENT_SECRET: str
    X_CLIENT_ID: str
    X_CLIENT_SECRET: str

    JWT_ALGORITHM: str

    DATABASE_URL: str

    EMAIL_SENDER: str
    EMAIL_PASSWORD: str

    class Config:
        env_file = ".env"


settings = Settings()
