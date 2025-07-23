from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    KAFKA_BOOTSTRAP_SERVERS: str = "kafka:29092"
    KAFKA_USER_CREATED_TOPIC: str = "user_created"
    KAFKA_PURCHASE_TOPIC: str = "purchase_requests"
    KAFKA_PURCHASE_RESPONSE_TOPIC: str = "purchase_responses"
    KAFKA_GROUP_ID: str = "balance_service_group"
    
    SECRET_KEY: str = "aboba"
    
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@balance_db:5432/balance_db"

    class Config:
        env_file = ".env"


settings = Settings()