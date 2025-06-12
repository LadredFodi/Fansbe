from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
import logging
import random

from .config.config import oauth
from .services.utils import create_user, update_user_password, create_access_token, send_message
from .services.selector import get_user_by_username, get_current_user, get_user_by_email

router = APIRouter()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/token")

logging.basicConfig(level=logging.INFO)

verification_codes = {}

# Запрос на регистрацию
@router.post("/register/request", response_class=JSONResponse)
async def request_registration(username: str = Form(...), password: str = Form(...), email: str = Form(...)):
    if await get_user_by_username(username) or await get_user_by_email(email):
        return JSONResponse({"detail": "Пользователь уже существует"}, status_code=400)
    
    code = random.randint(100000, 999999)

    if await send_message(email, code):
        verification_codes[email] = {
            "code": str(code),
            "username": username,
            "password": password,
            "attempts": 3
        }
        return JSONResponse({"detail": "Код подтверждения отправлен на email"})
    return JSONResponse({"detail": "Ошибка отправки кода подтверждения"}, status_code=500)


# Подтверждение регистрации
@router.post("/register/verify", response_class=JSONResponse)
async def verify_registration(email: str = Form(...), code: str = Form(...)):
    verification_data = verification_codes.get(email)
    
    if not verification_data:
        return JSONResponse({"detail": "Код подтверждения не запрошен или истек"}, status_code=400)
    
    if verification_data["attempts"] <= 0:
        verification_codes.pop(email)
        return JSONResponse({"detail": "Превышено количество попыток. Запросите новый код."}, status_code=400)
    
    if code != verification_data["code"]:
        verification_data["attempts"] -= 1
        return JSONResponse({
            "detail": f"Неверный код. Осталось попыток: {verification_data['attempts']}"
        }, status_code=400)
    
    result = await create_user(
        verification_data["username"],
        verification_data["password"],
        email
    )
    
    verification_codes.pop(email)
    
    if not result:
        return JSONResponse({"detail": "Ошибка при создании пользователя"}, status_code=500)
    
    return JSONResponse({"detail": "Пользователь успешно зарегистрирован"})


# Авторизация
@router.post("/token", response_class=JSONResponse)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = await get_user_by_username(form_data.username)
    if not user or user.password != form_data.password:
        return JSONResponse({"detail": "Неверные учетные данные"}, status_code=400)
    access_token = create_access_token({"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}


# Получение профиля пользователя
@router.get('/profile', response_class=JSONResponse)
async def profile(current_user=Depends(get_current_user)):
    return {"username": current_user.username}


# Редирект на Google
@router.get('/auth/google/login')
async def auth_google_login(request: Request):
    redirect_uri = "http://localhost:8000/auth/google/callback"
    return await oauth.google.authorize_redirect(request, redirect_uri)


# OAuth авторизация google
@router.get('/auth/google/callback')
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
        access_token = create_access_token({"sub": user.username})
        
        return JSONResponse({"access_token": access_token})
    except Exception as e:
        return JSONResponse({"detail": f"Ошибка входа через Google: {str(e)}"}, status_code=500)


# Редирект на X
@router.get('/auth/x/login')
async def auth_x_login(request: Request):
    redirect_uri = "http://localhost:8000/auth/x/callback"
    return await oauth.x.authorize_redirect(request, redirect_uri)


# OAuth авторизация X (Twitter)
@router.get('/auth/x/callback')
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
            
        access_token = create_access_token({"sub": username})
        return JSONResponse({"access_token": access_token})
        
    except Exception as e:
        return JSONResponse({"detail": f"Ошибка входа через X: {str(e)}"}, status_code=500)