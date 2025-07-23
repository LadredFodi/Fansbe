# Stories Microservice

Микросервис для управления историями (Stories) - фото/видео контентом, который активен 24 часа.

## Описание

Сервис позволяет:
- Создавать истории с фото/видео контентом
- Просматривать активные истории
- Отслеживать просмотры
- Скрывать/показывать истории (без удаления)
- Автоматически деактивировать истекшие истории

## Особенности

- **24-часовой срок жизни**: Истории автоматически становятся неактивными через 24 часа
- **Скрытие вместо удаления**: Истории не удаляются, а скрываются
- **Отслеживание просмотров**: Система отслеживает кто просмотрел историю
- **Поддержка медиа**: Изображения и видео
- **JWT аутентификация**: Интеграция с системой аутентификации

## API Endpoints

### Основные операции

- `GET /stories/all` - Получить все активные истории
- `GET /stories/my` - Получить мои истории
- `GET /stories/user/{user_id}` - Получить истории пользователя
- `POST /stories/create` - Создать новую историю
- `GET /stories/{story_id}` - Получить историю по ID

### Управление просмотрами

- `POST /stories/{story_id}/view` - Отметить историю как просмотренную
- `GET /stories/{story_id}/views` - Получить список просмотров
- `GET /stories/{story_id}/views/count` - Получить количество просмотров

### Управление видимостью

- `POST /stories/{story_id}/hide` - Скрыть историю
- `POST /stories/{story_id}/unhide` - Показать скрытую историю

### Дополнительные функции

- `GET /stories/stats` - Статистика историй пользователя
- `GET /stories/recent` - Последние истории
- `GET /stories/search` - Поиск историй по подписи
- `GET /stories/popular` - Популярные истории
- `GET /stories/media/{filename}` - Получить медиафайл
- `POST /stories/cleanup` - Очистка истекших историй

## Модели данных

### Stories
- `id` - Уникальный идентификатор
- `user_id` - ID пользователя-создателя
- `media_url` - URL медиафайла
- `media_type` - Тип медиа (image/video)
- `caption` - Подпись к истории
- `is_active` - Активна ли история
- `is_hidden` - Скрыта ли история
- `created_at` - Время создания
- `expires_at` - Время истечения (24 часа)

### StoryViews
- `id` - Уникальный идентификатор
- `story_id` - ID истории
- `viewer_id` - ID пользователя-просмотрщика
- `viewed_at` - Время просмотра

## Переменные окружения

Создайте файл `.env` со следующими переменными:

```env
SECRET_KEY=your_secret_key_here
JWT_ALGORITHM=HS256
DATABASE_URL=postgresql+asyncpg://postgres:postgres@stories_db:5432/stories_db
MEDIA_DIR=/app/media
STORIES_EXPIRE_HOURS=24
```

## Запуск

```bash
# Через Docker Compose
docker-compose up stories_service

# Или локально
cd stories
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8006
```

## Порт

Сервис работает на порту **8006** и доступен через Nginx по адресу `/stories/`. 