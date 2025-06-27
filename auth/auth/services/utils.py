import jwt
import logging
import asyncio
import aiosmtplib
from email.message import EmailMessage
from sqlalchemy.exc import IntegrityError
from sqlalchemy.future import select
from datetime import datetime, timedelta
from pydantic import EmailStr
from passlib.context import CryptContext


from db.db import AsyncSessionLocal
from db.models import User
from config.settings import settings
from .kafka_producer import kafka_producer


JWT_SECRET = settings.SECRET_KEY
JWT_ALGORITHM = settings.JWT_ALGORITHM
JWT_EXPIRE_MINUTES = int(settings.JWT_EXPIRE_MINUTES)
JWT_REFRESH_DAYS = int(settings.JWT_REFRESH_DAYS)

EMAIL_SENDER = settings.EMAIL_SENDER
EMAIL_PASSWORD = settings.EMAIL_PASSWORD

REFRESH_TOKEN_SECRET_KEY = settings.REFRESH_TOKEN_SECRET_KEY


pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Проверяем пароль
async def verify_password(plain_password: str, hashed_password: str) -> bool:
    return await asyncio.to_thread(
        pwd_context.verify, 
        plain_password, 
        hashed_password
    )


# Хеширует пароль
async def get_password_hash(password: str) -> str:
    return await asyncio.to_thread(pwd_context.hash, password)


# Отправляем письмо
async def send_message(email: str, code: int) -> bool:
    try:
        msg = EmailMessage()
        msg['Subject'] = 'Подтверждение регистрации'
        msg['From'] = EMAIL_SENDER
        msg['To'] = email
        msg.set_content(f'Ваш однорзаовый код: {code}!')

        async with aiosmtplib.SMTP(hostname='smtp.gmail.com', port=465, use_tls=True) as smtp:
            await smtp.login(EMAIL_SENDER, EMAIL_PASSWORD)
            await smtp.send_message(msg)

        logging.info("Письмо отправлено!")
        return True
    except Exception as e:
        logging.info(f'Ошибка: {e}')
        return False
    

# Создать пользователя
async def create_user(username: str, password: str, email: EmailStr) -> bool:
    async with AsyncSessionLocal() as db:
        try:
            user = User(username=username, password=password, email=email)
            db.add(user)
            await db.commit()
            await db.refresh(user)
            
            if username == 'temp_user':
                user.username = f"user{user.id}"
                await db.commit()
            
            try:
                await kafka_producer.send_user_created_event(user.id)
                logging.info(f"Successfully sent user_created event for user {user.id}")
            except Exception as e:
                logging.error(f"Failed to send user_created event for user {user.id}: {e}")
            
            return True
        except IntegrityError:
            await db.rollback()
            #logging.info(f"User creation failed for {username}. Username or email may already exist.")
            return False
        except Exception as e:
            await db.rollback()
            #logging.error(f"Error creating user {username}: {str(e)}")
            return False


# Обновить пароль пользователя
async def update_user_password(email: str, new_password: str):
    async with AsyncSessionLocal() as db:
        try:
            result = await db.execute(
                select(User).filter(User.email ==email)
            )
            user = result.scalar_one_or_none()
            
            if user:
                hashed_password = await get_password_hash(new_password)
                user.password = hashed_password
                await db.commit()
                return True
            return False
        except Exception as e:
            await db.rollback()
            #logging.error(f"Error updating password for user {email}: {str(e)}")
            return False


# Создать JWT токен доступа
def create_access_token(data: dict, expires_delta: timedelta = None) -> str:
    to_encode = data.copy()
    expire = datetime.now() + (expires_delta or timedelta(minutes=JWT_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)
    return encoded_jwt


# Создать refresh token
def create_refresh_token(data: dict, expires_delta: timedelta = None) -> str:
    to_encode = data.copy()
    expire = datetime.now() + (expires_delta or timedelta(days=JWT_REFRESH_DAYS))
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, REFRESH_TOKEN_SECRET_KEY, algorithm=JWT_ALGORITHM)
    return encoded_jwt


# Декодировать JWT токен доступа
def decode_access_token(token: str):
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


# Декодировать refresh token
def decode_refresh_token(token: str):
    try:
        payload = jwt.decode(token, REFRESH_TOKEN_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None