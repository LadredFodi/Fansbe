# API Микросервисов

## Требования

- Docker и Docker Compose
- Python 3.12+
- PostgreSQL

## Описание проекта

Проект состоит из двух микросервисов:

1. Auth Service (Сервис аутентификации)
2. Posts Service (Сервис управления постами)

## Переменные окружения

Создайте файл `.env` в корневой директории со следующими переменными:

```env
# Общие настройки
SECRET_KEY=ваш_секретный_ключ
JWT_ALGORITHM=HS256
DATABASE_URL=postgresql+asyncpg://postgres:postgres@db:5432/db

# Настройки Auth сервиса
REFRESH_TOKEN_SECRET_KEY=ваш_секретный_ключ_для_рефреш_токена
EMAIL_SENDER=ваша_почта@example.com
EMAIL_PASSWORD=пароль_приложения_почты

# Настройки OAuth
GOOGLE_CLIENT_ID=ваш_google_client_id
GOOGLE_CLIENT_SECRET=ваш_google_client_secret
X_CLIENT_ID=ваш_x_client_id
X_CLIENT_SECRET=ваш_x_client_secret
REDIRECT_URL=url_для_редиректа_после_oauth
OAUTH_REFRESH_TOKEN_EXPIRE_DAYS=30
OAUTH_ACCESS_TOKEN_EXPIRE_MINUTES=60
```

## Установка и запуск

1. Клонируйте репозиторий:

```bash
git clone <repository-url>
cd Api
```

2. Создайте файл .env с необходимыми переменными окружения

3. Запустите проект через Docker Compose:

```bash
docker-compose up --build
```

После запуска:

- Auth Service будет доступен на порту 8000

## API Документация

### Auth Service

#### Регистрация

- `POST /register/request`

  ```json
  {
    "username": "string",
    "password": "string",
    "email": "string"
  }
  ```

  Ответы:

  - `200`: Код подтверждения отправлен на email
  - `400`: Пользователь уже существует
  - `500`: Ошибка отправки кода

- `POST /register/verify`
  ```json
  {
    "email": "string",
    "code": "string" // 6-значный код
  }
  ```
  Ответы:
  - `200`: Пользователь успешно зарегистрирован
  - `400`: Неверный код или превышено количество попыток
  - `500`: Ошибка при создании пользователя

#### Авторизация

- `POST /token`

  ```json
  {
    "username": "string",
    "password": "string"
  }
  ```

  Ответ:

  ```json
  {
    "access_token": "string",
    "refresh_token": "string",
    "token_type": "bearer"
  }
  ```

- `POST /refresh`
  ```json
  {
    "refresh_token": "string"
  }
  ```
  Ответ:
  ```json
  {
    "access_token": "string",
    "refresh_token": "string",
    "token_type": "bearer"
  }
  ```
  Коды ответа:
  - `200`: Токены успешно обновлены
  - `401`: Некорректный refresh токен
  - `404`: Пользователь не найден

#### OAuth авторизация

- `GET /google/login`

  - Редирект на страницу авторизации Google

- `GET /google/callback`

  - Редирект на `REDIRECT_URL/?token={access_token}&refresh_token={refresh_token}`

- `GET /x/login`

  - Редирект на страницу авторизации X (Twitter)

- `GET /x/callback`
  - Редирект на `REDIRECT_URL/?token={access_token}&refresh_token={refresh_token}`

#### Сброс пароля

- `POST /forgot-password/request`

  ```json
  {
    "email": "string"
  }
  ```

  Ответы:

  - `200`: Код подтверждения отправлен на email
  - `404`: Пользователь с таким email не найден
  - `500`: Ошибка отправки кода

- `POST /forgot-password/verify`

  ```json
  {
    "email": "string",
    "code": "string" // 6-значный код
  }
  ```

  Ответы:

  - `200`: Код подтверждения верный
  - `400`: Неверный код, код истек или превышено количество попыток

- `POST /forgot-password/reset`
  ```json
  {
    "email": "string",
    "new_password": "string"
  }
  ```
  Ответы:
  - `200`: Пароль успешно изменен
  - `400`: Необходимо сначала подтвердить код
  - `500`: Ошибка при изменении пароля

## Документация API

Интерактивная документация доступна по следующим адресам:

- Auth Service Swagger UI: `http://localhost:8000/auth/docs`
- Auth Service ReDoc: `http://localhost:8000/auth/redoc`
