# Storage Service Module

Изолированный модуль для загрузки, хранения и выдачи файлов через API FastAPI с поддержкой различных backend'ов хранения.

## Возможности

- ✅ Загрузка файлов через API (multipart/form-data)
- ✅ Хранение метаданных в PostgreSQL
- ✅ Поддержка локального хранилища (для разработки)
- ✅ Поддержка S3-совместимого хранилища (Yandex Object Storage)
- ✅ Публичные и приватные файлы
- ✅ Временные подписанные ссылки (presigned URLs)
- ✅ Проверка прав доступа на уровне пользователя
- ✅ Ограничение размера файлов

## Архитектура

```
modules/storage_service/
├── __init__.py              # Инициализация модуля
├── models.py                # SQLAlchemy модели (StoredFile)
├── schemas.py               # Pydantic схемы для API
├── storage_adapter.py       # Адаптеры хранилищ (Local, S3)
├── service.py               # Бизнес-логика
├── router.py                # FastAPI роутер с endpoints
└── README.md                # Документация
```

## API Endpoints

### POST /storage/upload
Загрузка файла

**Параметры:**
- `file` (multipart/form-data) - файл для загрузки
- `is_public` (form field, optional) - сделать файл публично доступным (по умолчанию: false)

**Ответ:**
```json
{
  "file_id": "uuid",
  "filename": "example.jpg",
  "mime_type": "image/jpeg",
  "size": 12345,
  "is_public": false,
  "uploaded_at": "2025-11-14T12:00:00"
}
```

### GET /storage/file/{file_id}
Получение информации о файле и URL для скачивания

**Ответ:**
```json
{
  "file_id": "uuid",
  "filename": "example.jpg",
  "mime_type": "image/jpeg",
  "size": 12345,
  "is_public": false,
  "uploaded_at": "2025-11-14T12:00:00",
  "url": "https://storage.example.com/presigned-url"
}
```

### DELETE /storage/file/{file_id}
Удаление файла

**Ответ:**
```json
{
  "file_id": "uuid",
  "success": true,
  "message": "File deleted successfully"
}
```

### GET /storage/health
Health check endpoint

**Ответ:**
```json
{
  "status": "healthy",
  "service": "storage",
  "mode": "local"
}
```

## Конфигурация

### Общие настройки

```env
# Режим хранения: local или s3
STORAGE_MODE=local

# Путь для локального хранения (используется в режиме local)
STORAGE_LOCAL_PATH=./storage

# Максимальный размер файла в байтах (по умолчанию: 10MB)
STORAGE_MAX_FILE_SIZE=10485760
```

### Настройки S3 (Yandex Object Storage)

```env
# Режим S3
STORAGE_MODE=s3

# Yandex Object Storage настройки
S3_ENDPOINT_URL=https://storage.yandexcloud.net
S3_ACCESS_KEY_ID=your_access_key
S3_SECRET_ACCESS_KEY=your_secret_key
S3_BUCKET_NAME=your_bucket_name
S3_REGION=ru-central1

# Опционально: CDN URL для публичных файлов
S3_PUBLIC_URL=https://cdn.example.com

# Время жизни presigned URL (в секундах, по умолчанию: 3600)
S3_PRESIGNED_URL_EXPIRATION=3600
```

## Среды исполнения

### Local (Разработка)
```env
STORAGE_MODE=local
STORAGE_LOCAL_PATH=./storage
```
Файлы сохраняются на локальную файловую систему.

### Dev (Тестирование)
```env
STORAGE_MODE=s3
S3_ENDPOINT_URL=https://storage.yandexcloud.net
S3_BUCKET_NAME=dev-bucket
# ... другие S3 настройки
```
Файлы сохраняются в тестовый S3 bucket.

### Prod (Продакшн)
```env
STORAGE_MODE=s3
S3_ENDPOINT_URL=https://storage.yandexcloud.net
S3_BUCKET_NAME=prod-bucket
S3_PUBLIC_URL=https://cdn.example.com
# ... другие S3 настройки
```
Файлы сохраняются в продакшн bucket с CDN для публичных файлов.

## База данных

Модуль использует таблицу `stored_files` для хранения метаданных:

| Поле | Тип | Описание |
|------|-----|----------|
| id | UUID | Уникальный идентификатор |
| user_id | UUID | Владелец файла |
| filename | String(255) | Имя файла |
| key | Text | Путь/ключ в хранилище |
| mime_type | String(127) | MIME-тип |
| size | Integer | Размер в байтах |
| is_public | Boolean | Признак публичности |
| uploaded_at | DateTime | Дата загрузки |

## Миграция

Миграция Alembic уже создана:
```bash
# Применить миграцию (если используете alembic через poetry)
poetry run alembic upgrade head

# Или через make (если есть Makefile)
make migrate
```

## Безопасность

- ✅ Файлы доступны только владельцу (если не публичные)
- ✅ Проверка прав доступа на всех endpoints
- ✅ Ограничение размера файлов
- ✅ Уникальные ключи хранения с timestamp и UUID
- ✅ Presigned URLs с ограниченным временем жизни для приватных файлов

## Интеграция

Модуль автоматически интегрируется через систему dependency injection:

```yaml
# modules/modules.yaml
modules:
  - name: storage_service
    local_path: "modules/storage_service"
    version: "1.0.0"
    enabled: true
```

Модуль получает все необходимые зависимости:
- `get_db` - сессия базы данных
- `get_current_user_id` - текущий пользователь
- `config` - конфигурация приложения

## Пример использования

```python
import httpx

# Загрузка файла
async with httpx.AsyncClient() as client:
    files = {"file": ("example.jpg", open("example.jpg", "rb"), "image/jpeg")}
    data = {"is_public": "false"}
    response = await client.post(
        "http://localhost:8000/storage/upload",
        files=files,
        data=data,
        headers={"Authorization": f"Bearer {token}"}
    )
    file_info = response.json()
    file_id = file_info["file_id"]

# Получение файла
response = await client.get(
    f"http://localhost:8000/storage/file/{file_id}",
    headers={"Authorization": f"Bearer {token}"}
)
file_data = response.json()
download_url = file_data["url"]

# Удаление файла
response = await client.delete(
    f"http://localhost:8000/storage/file/{file_id}",
    headers={"Authorization": f"Bearer {token}"}
)
```

## Расширение

Для добавления нового backend хранения:

1. Создайте класс, наследующий `StorageAdapter`
2. Реализуйте методы: `upload()`, `get_url()`, `delete()`, `exists()`
3. Добавьте фабричный метод в `create_storage_adapter()`

Пример:
```python
class MinioStorageAdapter(StorageAdapter):
    async def upload(self, key: str, file: BinaryIO, content_type: str) -> str:
        # Ваша реализация
        pass
    
    # ... другие методы
```

## Зависимости

- `aioboto3` - для работы с S3
- `sqlalchemy` - ORM для работы с БД
- `fastapi` - веб-фреймворк
- `python-multipart` - для обработки multipart/form-data

## Лицензия

Часть AI Lab Constructor Core проекта.

