from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.security import OAuth2PasswordBearer
from pydantic import EmailStr
import logging
import random

from config.config import oauth
from services.utils import (
    create_user, update_user_password, create_access_token,
    send_message, get_password_hash, verify_password,
    create_refresh_token, decode_refresh_token)
from services.selector import get_user_by_username, get_current_user, get_user_by_email
from config.settings import settings
from config.variables import SecureDict, OAuth2PasswordRequestFormWithEmail
from schemas.user import User, UserVerification
from schemas.passwords import (
    ChangePassword, ForgotPasswordEmail, ForgotPasswordVerify, ForgotPasswordReset
)
from services.kafka_producer import kafka_producer

router = APIRouter()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/token")

logging.basicConfig(level=logging.INFO)

verification_codes = SecureDict()


# Запрос на регистрацию
@router.post("/register/request", response_class=JSONResponse)
async def request_registration(user: User):
    if await get_user_by_username(user.username) or await get_user_by_email(user.email):
        return JSONResponse({"detail": "Пользователь уже существует"}, status_code=400)
    
    code = random.randint(100000, 999999)

    if await send_message(user.email, code):
        verification_codes[user.email] = {
            "code": str(code),
            "username": user.username,
            "password": user.password,
            "attempts": 3
        }
        return JSONResponse({"detail": "Код подтверждения отправлен на email"})
    return JSONResponse({"detail": "Ошибка отправки кода подтверждения"}, status_code=500)


# Подтверждение регистрации
@router.post("/register/verify", response_class=JSONResponse)
async def verify_registration(user_verification: UserVerification):
    verification_data = verification_codes.get(user_verification.email)
    if not verification_data:
        return JSONResponse({"detail": "Код подтверждения не запрошен или истек"}, status_code=400)
    
    if verification_data["attempts"] <= 0:
        verification_codes.pop(user_verification.email)
        return JSONResponse({"detail": "Превышено количество попыток. Запросите новый код."}, status_code=400)
    
    if user_verification.code != verification_data["code"]:
        verification_data["attempts"] -= 1
        return JSONResponse({
            "detail": f"Неверный код. Осталось попыток: {verification_data['attempts']}"
        }, status_code=400)
    

    password = await get_password_hash(verification_data["password"])

    result = await create_user(
        verification_data["username"],
        password,
        user_verification.email
    )
    
    verification_codes.pop(user_verification.email)
    
    if not result:
        return JSONResponse({"detail": "Ошибка при создании пользователя"}, status_code=500)
    
    return JSONResponse({"detail": "Пользователь успешно зарегистрирован"})


# Авторизация
@router.post("/token", response_class=JSONResponse)
async def login(form_data: OAuth2PasswordRequestFormWithEmail = Depends()):
    user = await get_user_by_email(form_data.username)
    if not user or not await verify_password(form_data.password, user.password):
        return JSONResponse({"detail": "Неверные учетные данные"}, status_code=400)
    
    access_token = create_access_token({"sub": user.email, 'id': user.id})
    refresh_token = create_refresh_token({"sub": user.email, 'id': user.id})
    
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }


# Обновление токена
@router.post("/refresh", response_class=JSONResponse)
async def refresh(refresh_token: str = Form(...)):
    payload = decode_refresh_token(refresh_token)
    if not payload:
        return JSONResponse({"detail": "Не корректыный refresh_token"}, status_code=401)
        
    username = payload.get("sub")
    if not username:
        return JSONResponse({"detail": "Не корректыный refresh_token"}, status_code=401)
    
    user_id = payload.get("id")
    if not user_id:
        return JSONResponse({"detail": "Не корректыный refresh_token"}, status_code=401)
        
    user = await get_user_by_username(username)
    if not user:
        return JSONResponse({"detail": "Пользователь не найден"}, status_code=404)
    
    oauth_provider = payload.get("oauth_provider")
    oauth_token = payload.get("oauth_token")
    
    if oauth_provider and oauth_token:
        try:
            if oauth_provider == "google":
                new_token = await oauth.google.refresh_token(oauth_token)
                oauth_refresh_token = new_token.get("refresh_token", oauth_token)
            elif oauth_provider == "x":
                new_token = await oauth.x.refresh_token(oauth_token)
                oauth_refresh_token = new_token.get("refresh_token", oauth_token)
            else:
                return JSONResponse({"detail": "Неизвестный OAuth провайдер"}, status_code=400)
                
            token_data = {
                "sub": username,
                'id': user_id,
                "oauth_provider": oauth_provider,
                "oauth_token": oauth_refresh_token
            }
        except Exception as e:
            logging.error(f"Не удалось обновить OAuth токен: {str(e)}")
            token_data = {"sub": username, 'id': user_id}
    else:
        token_data = {"sub": username, 'id': user_id}
        
    new_access_token = create_access_token(token_data)
    new_refresh_token = create_refresh_token(token_data)
    
    return {
        "access_token": new_access_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer"
    }


# Редирект на Google
@router.get('/google/login')
async def auth_google_login(request: Request):
    redirect_uri = "http://localhost:8000/auth/google/callback"
    return await oauth.google.authorize_redirect(request, redirect_uri)


# OAuth авторизация google
@router.get('/google/callback')
async def auth_google_callback(request: Request):
    try:
        token = await oauth.google.authorize_access_token(request)
        user_info = None
        id_token = token.get('id_token') if isinstance(token, dict) else None
        if id_token:
            try:
                user_info = await oauth.google.parse_id_token(request, token)
            except Exception as e:
                user_info = {"error": str(e), "raw_token": token}
        else:
            resp = await oauth.google.get('userinfo', token=token)
            user_info = await resp.json()

        if 'userinfo' in user_info:
            user_info = user_info['userinfo']
        elif 'raw_token' in user_info and 'userinfo' in user_info['raw_token']:
            user_info = user_info['raw_token']['userinfo']
        email = user_info.get('email')
        user = await get_user_by_email(email)
        if not user:
            await create_user('temp_user', 'oauth_google', email)
            user = await get_user_by_email(email)
        else:
            await update_user_password(user.username, 'oauth_google')
        
        token_data = {
            "sub": user.username,
            'id': user.id,
            "oauth_provider": "google",
            "oauth_token": token.get("refresh_token"),
        }
        
        access_token = create_access_token(token_data)
        refresh_token = create_refresh_token(token_data)
        
        return RedirectResponse(f'{settings.REDIRECT_URL}/?token={access_token}&refresh_token={refresh_token}')
    except Exception as e:
        return JSONResponse({"detail": f"Ошибка входа через Google: {str(e)}"}, status_code=500)


# Редирект на X
@router.get('/x/login')
async def auth_x_login(request: Request):
    redirect_uri = "http://localhost:8000/auth/x/callback"
    return await oauth.x.authorize_redirect(request, redirect_uri)


# OAuth авторизация X (Twitter)
@router.get('/x/callback')
async def auth_x_callback(request: Request):
    try:
        token = await oauth.x.authorize_access_token(request)
        resp = await oauth.x.get('users/me', token=token)
        profile = resp.json() if hasattr(resp, 'json') else resp
        
        username = None
        if isinstance(profile, dict):
            data = profile.get('data', {})
            username = data.get('username') or data.get('id')
        else:
            return JSONResponse({"detail": "Не верные данные с X"}, status_code=500)
            
        if not username:
            return JSONResponse({"detail": "Имя пользователя не найдено в профиле"}, status_code=500)
            
        user = await get_user_by_username(username)
        if not user:
            await create_user(username, 'oauth_x', f'{username}@x.com')
        else:
            await update_user_password(username, 'oauth_x')
        
        token_data = {
            "sub": user.username,
            'id': user.id,
            "oauth_provider": "x",
            "oauth_token": token.get("refresh_token"),
        }
        
        access_token = create_access_token(token_data)
        refresh_token = create_refresh_token(token_data)
        
        return RedirectResponse(f'{settings.REDIRECT_URL}?token={access_token}&refresh_token={refresh_token}')
        
    except Exception as e:
        return JSONResponse({"detail": f"Ошибка входа через X: {str(e)}"}, status_code=500)


@router.post('/change-password', response_class=JSONResponse)
async def change_password(
    data: ChangePassword,
    current_user=Depends(get_current_user)
):
    if not await verify_password(data.current_password, current_user.password):
        return JSONResponse({"detail": "Неверный текущий пароль"}, status_code=400)
    
    if await update_user_password(current_user.email, data.new_password):
        return JSONResponse({"detail": "Пароль успешно изменен"})
    
    return JSONResponse({"detail": "Ошибка при изменении пароля"}, status_code=500)


@router.post('/forgot-password/request', response_class=JSONResponse)
async def forgot_password_request(email: ForgotPasswordEmail):
    user = await get_user_by_email(email.email)
    if not user:
        return JSONResponse({"detail": "Пользователь с таким email не найден"}, status_code=404)
    
    code = random.randint(100000, 999999)

    if await send_message(email.email, code):
        verification_codes[email.email] = {
            "code": str(code),
            "attempts": 3,
            "verified": False
        }
        return JSONResponse({"detail": "Код подтверждения отправлен на email"})
    return JSONResponse({"detail": "Ошибка отправки кода подтверждения"}, status_code=500)


@router.post('/forgot-password/verify', response_class=JSONResponse)
async def forgot_password_verify(verify_data: ForgotPasswordVerify):
    verification_data = verification_codes.get(verify_data.email)
    if not verification_data:
        return JSONResponse({"detail": "Код подтверждения не запрошен или истек"}, status_code=400)
    
    if verification_data["attempts"] <= 0:
        verification_codes.pop(verify_data.email)
        return JSONResponse({"detail": "Превышено количество попыток. Запросите новый код."}, status_code=400)
    
    if verify_data.code != verification_data["code"]:
        verification_data["attempts"] -= 1
        return JSONResponse({
            "detail": f"Неверный код. Осталось попыток: {verification_data['attempts']}"
        }, status_code=400)
    
    verification_data["verified"] = True
    verification_codes[verify_data.email] = verification_data
    return JSONResponse({"detail": "Код подтверждения верный"})


@router.post('/forgot-password/reset', response_class=JSONResponse)
async def forgot_password_reset(reset_data: ForgotPasswordReset):
    verification_data = verification_codes.get(reset_data.email)
    if not verification_data:
        return JSONResponse({"detail": "Код подтверждения не запрошен или истек"}, status_code=400)
    
    if not verification_data.get("verified", False):
        return JSONResponse({"detail": "Необходимо сначала подтвердить код"}, status_code=400)

    password = reset_data.new_password
    if await update_user_password(reset_data.email, password):
        verification_codes.pop(reset_data.email)
        return JSONResponse({"detail": "Пароль успешно изменен"})
    
    return JSONResponse({"detail": "Ошибка при изменении пароля"}, status_code=500)
    

# Тестовый эндпоинт для отправки события создания пользователя
@router.post("/test-send-event/{user_id}", response_class=JSONResponse)
async def test_send_user_created_event(user_id: int):
    try:
        await kafka_producer.send_user_created_event(user_id)
        return JSONResponse({"detail": f"Event sent for user_id: {user_id}"})
    except Exception as e:
        return JSONResponse({"detail": f"Error sending event: {str(e)}"}, status_code=500)
    
