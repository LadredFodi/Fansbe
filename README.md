## Требования

- Docker и Docker Compose
- Python 3.12+

## Переменные окружения

Создайте файл `.env` в корневой директории со следующими переменными:

```env
SECRET_KEY=ваш_секретный_ключ
REFRESH_TOKEN_SECRET_KEY=ваш_секретный_ключ_для_рефреш_токена
GOOGLE_CLIENT_ID=ваш_google_client_id
GOOGLE_CLIENT_SECRET=ваш_google_client_secret
X_CLIENT_ID=ваш_x_client_id
X_CLIENT_SECRET=ваш_x_client_secret
JWT_ALGORITHM=HS256
DATABASE_URL=postgresql+asyncpg://postgres:postgres@db:5432/posts
EMAIL_SENDER=ваша_почта@example.com
EMAIL_PASSWORD=пароль_приложения_почты
REDIRECT_URL=url_для_редиректа_после_oauth
OAUTH_REFRESH_TOKEN_EXPIRE_DAYS=30
OAUTH_ACCESS_TOKEN_EXPIRE_MINUTES=60
```

## Установка и настройка

1. Клонируйте репозиторий:

```bash
git clone <repository-url>
cd Api
```

2. Соберите и запустите с помощью Docker Compose:

```bash
docker-compose up --build
```

API будет доступен по адресу `http://localhost:8000`

### Authentication API

#### Регистрация

- `POST /register/request`

  ```json
  {
    "username": "string", // Имя пользователя
    "password": "string", // Пароль
    "email": "string" // Email для подтверждения
  }
  ```

  Ответ:

  - `200`: Код подтверждения отправлен на email
  - `400`: Пользователь уже существует
  - `500`: Ошибка отправки кода

- `POST /register/verify`
  ```json
  {
    "email": "string", // Email, на который был отправлен код
    "code": "string" // 6-значный код подтверждения
  }
  ```
  Ответ:
  - `200`: Пользователь успешно зарегистрирован
  - `400`: Неверный код или превышено количество попыток
  - `500`: Ошибка при создании пользователя

#### Авторизация

- `POST /token`

  ```json
  {
    "username": "string", // Имя пользователя
    "password": "string" // Пароль
  }
  ```

  Ответ:

  ```json
  {
    "access_token": "string", // JWT токен
    "refresh_token": "string", // Refresh токен
    "token_type": "bearer"
  }
  ```

- `POST /refresh`

  ```json
  {
    "refresh_token": "string" // Refresh токен
  }
  ```

  - Для обычной авторизации: создаёт новую пару токенов
  - Для OAuth авторизации: обновляет токены с провайдером (Google или X) и создаёт новую пару токенов

  Ответ:

  ```json
  {
    "access_token": "string", // Новый JWT токен
    "refresh_token": "string", // Новый refresh токен
    "token_type": "bearer"
  }
  ```

  Коды ответа:

  - `200`: Токены успешно обновлены
  - `401`: Некорректный refresh токен
  - `404`: Пользователь не найден
  - `400`: Неизвестный OAuth провайдер

- `POST /change-password`

  - Требуется: Bearer токен в заголовке Authorization

  ```json
  {
    "current_password": "string", // Текущий пароль
    "new_password": "string" // Новый пароль
  }
  ```

  Ответ:

  - `200`: Пароль успешно изменен
  - `400`: Неверный текущий пароль
  - `500`: Ошибка при изменении пароля

- `GET /profile`
  - Требуется: Bearer токен в заголовке Authorization
  - Ответ:
    ```json
    {
      "username": "string" // Имя пользователя
    }
    ```

#### OAuth Авторизация

- `GET /auth/google/login`

  - Редирект на страницу авторизации Google

- `GET /auth/google/callback`

  - После успешной авторизации через Google, произойдет редирект на `REDIRECT_URL/?token={access_token}&refresh_token={refresh_token}`
  - Токены включают информацию о провайдере OAuth и refresh token от Google

- `GET /auth/x/login`

  - Редирект на страницу авторизации X (Twitter)

- `GET /auth/x/callback`
  - После успешной авторизации через X, произойдет редирект на `REDIRECT_URL/?token={access_token}&refresh_token={refresh_token}`
  - Токены включают информацию о провайдере OAuth и refresh token от X

## Документация

После запуска сервера вы можете получить доступ к:

- Интерактивной документации API (Swagger UI): `http://localhost:8000/docs`
- Альтернативной документации API (ReDoc): `http://localhost:8000/redoc`
