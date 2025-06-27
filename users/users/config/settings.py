from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str

    SECRET_KEY: str
    
    KAFKA_BOOTSTRAP_SERVERS: str = "kafka:29092"
    KAFKA_GROUP_ID: str = "users_service"
    KAFKA_USER_CREATED_TOPIC: str = "user_created"

    class Config:
        env_file = ".env"


settings = Settings()
