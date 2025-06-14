from pydantic import BaseModel, EmailStr


# Схема для пользователя
class User(BaseModel):
    username: str | None = None
    password: str
    email: EmailStr


# Схема верификации пользователя
class UserVerification(BaseModel):
    email: EmailStr
    code: str

