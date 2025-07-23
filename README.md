# API Микросервисов

## Требования

- Docker и Docker Compose
- Python 3.12+
- PostgreSQL

## Описание проекта

Проект представляет собой **микросервисную архитектуру** с шестью основными сервисами:

1. **Auth Service** (Аутентификация) - порт 8001
2. **Users Service** (Профили пользователей) - порт 8002  
3. **Posts Service** (Управление постами) - порт 8003
4. **Follow Service** (Подписки) - порт 8004
5. **Balance Service** (Баланс) - порт 8005
6. **Stories Service** (Истории) - порт 8006

Все запросы проходят через **Nginx reverse proxy** на порт **8000**.

### 🌐 Базовый URL
```
http://localhost:8000
```

### 📊 Структура URL
```
http://localhost:8000/{сервис}/{эндпоинт}
```

### 🆕 Stories Service API

**Базовый путь:** `/stories`

- **Получить все активные истории**
  ```
  GET /stories/all
  Authorization: Bearer {token}
  ```
  Ответ:
  ```json
  {
    "stories": [
      {
        "id": 1,
        "user_id": 1,
        "media_url": "/stories/media/filename.jpg",
        "media_type": "image",
        "caption": "Моя история",
        "is_active": true,
        "is_hidden": false,
        "created_at": "2023-12-01T10:00:00",
        "expires_at": "2023-12-02T10:00:00",
        "views_count": 5,
        "is_viewed": false
      }
    ],
    "total": 1
  }
  ```

- **Создать новую историю**
  ```
  POST /stories/create
  Authorization: Bearer {token}
  Content-Type: multipart/form-data

  story_data: {
    "caption": "Описание истории"
  }
  media_file: [файл]
  ```
  Ответ:
  ```json
  {
    "id": 1,
    "user_id": 1,
    "media_url": "/stories/media/filename.jpg",
    "media_type": "image",
    "caption": "Описание истории",
    "is_active": true,
    "is_hidden": false,
    "created_at": "2023-12-01T10:00:00",
    "expires_at": "2023-12-02T10:00:00",
    "views_count": 0,
    "is_viewed": false
  }
  ```

- **Получить мои истории**
  ```
  GET /stories/my?include_hidden=false
  Authorization: Bearer {token}
  ```

- **Получить истории пользователя**
  ```
  GET /stories/user/{user_id}
  Authorization: Bearer {token}
  ```

- **Отметить историю как просмотренную**
  ```
  POST /stories/{story_id}/view
  Authorization: Bearer {token}
  ```

- **Скрыть историю**
  ```
  POST /stories/{story_id}/hide
  Authorization: Bearer {token}
  ```

- **Показать скрытую историю**
  ```
  POST /stories/{story_id}/unhide
  Authorization: Bearer {token}
  ```

- **Получить статистику историй**
  ```
  GET /stories/stats
  Authorization: Bearer {token}
  ```
  Ответ:
  ```json
  {
    "total_stories": 10,
    "active_stories": 3,
    "hidden_stories": 2,
    "total_views": 150
  }
  ```

- **Поиск историй**
  ```
  GET /stories/search?q=поисковый_запрос
  Authorization: Bearer {token}
  ```

- **Получить популярные истории**
  ```
  GET /stories/popular?limit=20
  Authorization: Bearer {token}
  ```

- **Получить медиафайл**
  ```
  GET /stories/media/{filename}
  ```

- **Очистка истекших историй**
  ```
  POST /stories/cleanup
  Authorization: Bearer {token}
  ```

## Переменные окружения

Создайте файлы `.env` в директориях каждого сервиса со следующими переменными:

### Auth Service (.env)
```env
SECRET_KEY=ваш_секретный_ключ
JWT_ALGORITHM=HS256
DATABASE_URL=postgresql+asyncpg://postgres:postgres@auth_db:5432/auth_db
REFRESH_TOKEN_SECRET_KEY=ваш_секретный_ключ_для_рефреш_токена
EMAIL_SENDER=ваша_почта@example.com
EMAIL_PASSWORD=пароль_приложения_почты
GOOGLE_CLIENT_ID=ваш_google_client_id
GOOGLE_CLIENT_SECRET=ваш_google_client_secret
X_CLIENT_ID=ваш_x_client_id
X_CLIENT_SECRET=ваш_x_client_secret
REDIRECT_URL=url_для_редиректа_после_oauth
OAUTH_REFRESH_TOKEN_EXPIRE_DAYS=30
OAUTH_ACCESS_TOKEN_EXPIRE_MINUTES=60
```

### Users Service (.env)
```env
SECRET_KEY=ваш_секретный_ключ
JWT_ALGORITHM=HS256
DATABASE_URL=postgresql+asyncpg://postgres:postgres@users_db:5432/users_db
```

### Posts Service (.env)
```env
SECRET_KEY=ваш_секретный_ключ
JWT_ALGORITHM=HS256
DATABASE_URL=postgresql+asyncpg://postgres:postgres@posts_db:5432/posts_db
MEDIA_DIR=/app/media
```

## Установка и запуск

1. Клонируйте репозиторий:

```bash
git clone <repository-url>
cd FULL_API
```

2. Создайте файлы .env с необходимыми переменными окружения в каждой директории сервиса

3. Запустите проект через Docker Compose:

```bash
docker-compose up --build
```

После запуска:
- Auth Service доступен на порту 8001 (через /auth)
- Users Service доступен на порту 8002 (через /users)  
- Posts Service доступен на порту 8003 (через /posts)
- Follow Service доступен на порту 8004 (через /follows)
- Balance Service доступен на порту 8005 (через /balance)
- Stories Service доступен на порту 8006 (через /stories)
- Nginx reverse proxy доступен на порту 8000

**Обращаться к API по:** `http://localhost:8000/{service}/{endpoint}`

**Примеры:**
- `http://localhost:8000/stories/all` - все активные истории
- `http://localhost:8000/stories/my` - мои истории
- `http://localhost:8000/stories/create` - создать историю

---

## 🔐 Auth Service API

### Базовый путь: `/auth`

#### Регистрация

**Шаг 1: Запрос регистрации**
```http
POST /auth/register/request
Content-Type: application/json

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

**Шаг 2: Подтверждение регистрации**
```http
POST /auth/register/verify
Content-Type: application/json

{
  "email": "string",
  "code": "string"
}
```

Ответы:
- `200`: Пользователь успешно зарегистрирован
- `400`: Неверный код или превышено количество попыток
- `500`: Ошибка при создании пользователя

#### Авторизация

**Получение токена**
```http
POST /auth/token
Content-Type: application/x-www-form-urlencoded

username=user@example.com&password=password123
```

Ответ:
```json
{
  "access_token": "string",
  "refresh_token": "string", 
  "token_type": "bearer"
}
```

**Обновление токена**
```http
POST /auth/refresh
Content-Type: application/x-www-form-urlencoded

refresh_token=your_refresh_token
```

Ответы:
- `200`: Токены успешно обновлены
- `401`: Некорректный refresh токен
- `404`: Пользователь не найден

#### OAuth авторизация

**Google OAuth**
```http
GET /auth/google/login
```
Редирект на страницу авторизации Google

```http
GET /auth/google/callback
```
Редирект на `REDIRECT_URL/?token={access_token}&refresh_token={refresh_token}`

**X (Twitter) OAuth**
```http
GET /auth/x/login
```
Редирект на страницу авторизации X

```http
GET /auth/x/callback
```
Редирект на `REDIRECT_URL/?token={access_token}&refresh_token={refresh_token}`

#### Управление паролем

**Смена пароля**
```http
POST /auth/change-password
Authorization: Bearer {token}
Content-Type: application/json

{
  "current_password": "string",
  "new_password": "string"
}
```

Ответы:
- `200`: Пароль успешно изменен
- `400`: Неверный текущий пароль
- `500`: Ошибка при изменении пароля

**Восстановление пароля**

Шаг 1: Запрос кода
```http
POST /auth/forgot-password/request
Content-Type: application/json

{
  "email": "string"
}
```

Шаг 2: Подтверждение кода
```http
POST /auth/forgot-password/verify
Content-Type: application/json

{
  "email": "string",
  "code": "string"
}
```

Шаг 3: Установка нового пароля
```http
POST /auth/forgot-password/reset
Content-Type: application/json

{
  "email": "string", 
  "new_password": "string"
}
```

---

## 👥 Users Service API

### Базовый путь: `/users`

#### Пользователи

**Получение всех пользователей**
```http
GET /users/all-users
```

Ответ:
```json
{
  "users": [
    {
      "id": 1,
      "name": "string",
      "username": "string",
      "description": "string", 
      "is_verify": false
    }
  ],
  "total": 1
}
```

**Получение профиля**
```http
GET /users/profile
Authorization: Bearer {token}
```

Или по ID пользователя:
```http
GET /users/profile?user_id=123
```

Ответ:
```json
{
  "id": 1,
  "name": "string",
  "username": "string", 
  "description": "string",
  "is_verify": false
}
```

**Обновление профиля**
```http
PUT /users/profile/update
Authorization: Bearer {token}
Content-Type: application/json

{
  "name": "string",
  "username": "string",
  "description": "string"
}
```

---

## 📝 Posts Service API

### Базовый путь: `/posts`

#### Посты

- **Получить все посты**
  ```
  GET /posts/all
  Authorization: Bearer {token}
  ```
  Ответ:
  ```json
  {
    "posts": [
      {
        "description": "string",
        "media": [
          {
            "url": "/posts/media/filename.jpg",
            "type": "string"
          }
        ],
        "price": 100.0,
        "is_closed": false,
        "is_vip": false,
        "created_at": "2023-12-01T10:00:00"
      }
    ]
  }
  ```

- **Получить мои посты**
  ```
  GET /posts/my
  Authorization: Bearer {token}
  ```

- **Создать новый пост**
  ```
  POST /posts/new
  Authorization: Bearer {token}
  Content-Type: multipart/form-data

  request: {
    "description": "string",
    "is_closed": false,
    "is_vip": false,
    "price": 50.0,
    "tag_ids": [1, 2]
  }
  uploaded_files: [файлы]
  ```
  Ответы:
  - `201`: Пост успешно создан
  - `400`: Ошибка создания поста

- **Получить медиафайл**
  ```
  GET /posts/media/{filename}
  ```

#### Теги

- **Создать тег**
  ```
  POST /posts/tags
  Authorization: Bearer {token}
  Content-Type: application/json

  {
    "name": "string"
  }
  ```
  Ответ:
  ```json
  {
    "id": 1,
    "name": "string",
    "user_id": 1
  }
  ```

- **Получить свои теги**
  ```
  GET /posts/tags/my
  Authorization: Bearer {token}
  ```
  Ответ:
  ```json
  [
    {
      "id": 1,
      "name": "string",
      "user_id": 1
    }
  ]
  ```

- **Получить тег по ID**
  ```
  GET /posts/tags/{tag_id}
  ```
  Ответ:
  ```json
  {
    "id": 1,
    "name": "string",
    "user_id": 1
  }
  ```

- **Получить посты по тегу**
  ```
  GET /posts/tags/{tag_id}/posts
  Authorization: Bearer {token}
  ```
  Ответ:
  ```json
  {
    "posts": [ ... ]
  }
  ```

- **Получить теги пользователя по user_id**
  ```
  GET /posts/tags/users/{user_id}
  ```
  Ответ:
  ```json
  [
    {
      "id": 1,
      "name": "string",
      "user_id": 1
    }
  ]
  ```

#### Лайки

- **Лайкнуть пост**
  ```
  POST /posts/like/{post_id}
  Authorization: Bearer {token}
  ```
  Ответ:
  - `200`: Пост лайкнут
  - `400`: Ошибка при лайке

- **Убрать лайк**
  ```
  DELETE /posts/unlike/{post_id}
  Authorization: Bearer {token}
  ```
  Ответ:
  - `200`: Лайк убран
  - `400`: Ошибка при удалении лайка

- **Получить количество лайков**
  ```
  GET /posts/likes/{post_id}/count
  ```
  Ответ:
  ```json
  {
    "likes_count": 5
  }
  ```

- **Получить пользователей, лайкнувших пост**
  ```
  GET /posts/likes/{post_id}
  ```
  Ответ:
  ```json
  [
    {
      "id": 1,
      "user_id": 2,
      "post_id": 5
    }
  ]
  ```

---

## 💰 Balance Service API

**Базовый путь:** `/balance`

- **Получить баланс пользователя**
  ```
  GET /balance/all-balance?user_id={user_id}
  ```
  Ответ:
  ```json
  {
    "balance": {
      "user_id": 1,
      "amount": 100.0
    }
  }
  ```

- **Создать баланс вручную (тестовый)**
  ```
  POST /balance/create-balance/{user_id}
  ```
  Ответ:
  ```json
  {
    "success": true,
    "balance": {
      "user_id": 1,
      "amount": 0.0
    }
  }
  ```

- **Пополнить баланс вручную (тестовый)**
  ```
  POST /balance/add-balance/{user_id}?amount=50.0
  ```
  Ответ:
  ```json
  {
    "success": true,
    "balance": {
      "user_id": 1,
      "amount": 150.0
    }
  }
  ```

- **Отправить чаевые другому пользователю**
  ```
  POST /balance/tip
  Authorization: Bearer {token}
  Content-Type: application/x-www-form-urlencoded

  target_id={user_id}&amount={float}
  ```
  Ответ (успех):
  ```json
  {
    "success": true,
    "message": "{amount} успешно переведено пользователю {target_id}"
  }
  ```
  Ответ (ошибка):
  ```json
  {
    "detail": "Причина ошибки"
  }
  ```

---

## 👥 Follow Service API

**Базовый путь:** `/follows`

- **Подписаться на пользователя**
  ```
  POST /follows/follow/{target_id}
  Authorization: Bearer {token}
  ```
  Ответ:
  ```json
  {
    "success": "Теперь вы следуете за {target_id}!"
  }
  ```

- **Отписаться от пользователя**
  ```
  POST /follows/unfollow/{target_id}
  Authorization: Bearer {token}
  ```
  Ответ:
  ```json
  {
    "success": "Вы больше не следуете за {target_id}!"
  }
  ```

- **Оформить платную подписку**
  ```
  POST /follows/subscribe/{target_id}
  Authorization: Bearer {token}
  Content-Type: application/json

  {
    "type": "free" // или "paid"
  }
  ```
  Ответ:
  ```json
  {
    "success": "Теперь вы подписаны на {target_id}!"
  }
  ```

- **Отписаться от подписки**
  ```
  POST /follows/unsubscribe/{target_id}
  Authorization: Bearer {token}
  ```
  Ответ:
  ```json
  {
    "success": "Вы отписались от {target_id}!"
  }
  ```

- **Получить статистику подписок**
  ```
  GET /follow/stats?target_id={user_id}
  Authorization: Bearer {token}
  ```
  Ответ:
  ```json
  {
    "followers": 10,
    "following": 5,
    "subscribers": 3
  }
  ```

- **Получить списки подписчиков/подписок**
  ```
  GET /follow/lists?target_id={user_id}
  Authorization: Bearer {token}
  ```
  Ответ:
  ```json
  {
    "followers": [1,2,3],
    "following": [4,5,6],
    "subscribers": [7,8]
  }
  ```

---

## 🔑 Аутентификация

Для защищенных эндпоинтов используйте Bearer токен в заголовке:

```http
Authorization: Bearer {your_access_token}
```

---

## 📚 Интерактивная документация

Swagger UI документация доступна по адресам:

- **Auth Service**: `http://localhost:8000/auth/docs`
- **Users Service**: `http://localhost:8000/users/docs`  
- **Posts Service**: `http://localhost:8000/posts/docs`
- **Follow Service**: `http://localhost:8000/follows/docs`
- **Balance Service**: `http://localhost:8000/balance/docs`
- **Stories Service**: `http://localhost:8000/stories/docs`

ReDoc документация:

- **Auth Service**: `http://localhost:8000/auth/redoc`
- **Users Service**: `http://localhost:8000/users/redoc`
- **Posts Service**: `http://localhost:8000/posts/redoc`
- **Follow Service**: `http://localhost:8000/follows/redoc`
- **Balance Service**: `http://localhost:8000/balance/redoc`
- **Stories Service**: `http://localhost:8000/stories/redoc`

---

## ⚠️ Важные особенности

- **CORS**: Настроен для всех источников
- **Максимальный размер файла**: 100MB (настройка nginx)
- **Kafka**: Используется для межсервисной коммуникации между auth и users сервисами
- **База данных**: PostgreSQL (отдельная БД для каждого сервиса)
- **Токены**: JWT с отдельными access и refresh токенами
- **Email верификация**: Отправка кодов подтверждения при регистрации и восстановлении пароля

---

## 🏗️ Архитектура

- **Микросервисы**: Каждый сервис работает независимо
- **Message Broker**: Apache Kafka для асинхронного обмена сообщениями
- **Reverse Proxy**: Nginx для маршрутизации запросов
- **Базы данных**: Отдельная PostgreSQL для каждого сервиса
- **Контейнеризация**: Docker и Docker Compose
