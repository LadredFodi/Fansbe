## Требования

- Docker и Docker Compose
- Python 3.12+

## Переменные окружения

Создайте файл `.env` в корневой директории со следующими переменными:

```env
SECRET_KEY=ваш_секретный_ключ
GOOGLE_CLIENT_ID=ваш_google_client_id
GOOGLE_CLIENT_SECRET=ваш_google_client_secret
X_CLIENT_ID=ваш_x_client_id
X_CLIENT_SECRET=ваш_x_client_secret
JWT_ALGORITHM=HS256
DATABASE_URL=postgresql+asyncpg://postgres:postgres@db:5432/posts
EMAIL_SENDER=ваша_почта@example.com
EMAIL_PASSWORD=пароль_приложения_почты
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

## Конечные точки API

### Аутентификация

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
    "token_type": "bearer"
  }
  ```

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

  - Ответ после успешной авторизации через Google:
    ```json
    {
      "access_token": "string" // JWT токен
    }
    ```

- `GET /auth/x/login`

  - Редирект на страницу авторизации X (Twitter)

- `GET /auth/x/callback`
  - Ответ после успешной авторизации через X:
    ```json
    {
      "access_token": "string" // JWT токен
    }
    ```

## Документация

После запуска сервера вы можете получить доступ к:

- Интерактивной документации API (Swagger UI): `http://localhost:8000/docs`
- Альтернативной документации API (ReDoc): `http://localhost:8000/redoc`
