from pydantic import BaseModel, EmailStr


# Схема для смены пароля
class ChangePassword(BaseModel):
    current_password: str
    new_password: str


# Схемы для сброса пароля
class ForgotPasswordEmail(BaseModel):
    email: EmailStr

class ForgotPasswordVerify(BaseModel):
    email: EmailStr
    code: str

class ForgotPasswordReset(BaseModel):
    email: EmailStr
    new_password: str