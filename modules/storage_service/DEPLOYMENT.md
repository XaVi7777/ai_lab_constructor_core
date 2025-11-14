# Storage Service - Инструкция по развертыванию

## Быстрый старт

### 1. Установка зависимостей

```bash
# Установить aioboto3 для работы с S3
poetry add aioboto3

# Или через pip
pip install aioboto3
```

### 2. Конфигурация

Добавьте в ваш `.env` файл:

#### Для локальной разработки:
```env
STORAGE_MODE=local
STORAGE_LOCAL_PATH=./storage
STORAGE_MAX_FILE_SIZE=10485760
```

#### Для Yandex Object Storage:
```env
STORAGE_MODE=s3
S3_ENDPOINT_URL=https://storage.yandexcloud.net
S3_ACCESS_KEY_ID=your_access_key
S3_SECRET_ACCESS_KEY=your_secret_key
S3_BUCKET_NAME=your_bucket_name
S3_REGION=ru-central1
S3_PUBLIC_URL=https://your-cdn-url.com  # опционально
S3_PRESIGNED_URL_EXPIRATION=3600
STORAGE_MAX_FILE_SIZE=10485760
```

### 3. Применение миграций

```bash
# Через Poetry
poetry run alembic upgrade head

# Или через Python
python -m alembic upgrade head

# Или через make (если есть Makefile)
make migrate
```

### 4. Активация модуля

Модуль уже добавлен в `modules/modules.yaml`:

```yaml
- name: storage_service
  local_path: "modules/storage_service"
  version: "1.0.0"
  enabled: true
```

### 5. Запуск

```bash
# Запустить приложение
poetry run uvicorn main:app --reload

# Или через make
make start
```

## Настройка Yandex Object Storage

### Создание bucket

1. Перейдите в [Yandex Cloud Console](https://console.cloud.yandex.ru/)
2. Выберите Object Storage
3. Создайте новый bucket
4. Настройте доступ:
   - Для dev/staging: публичный или приватный
   - Для prod: приватный с CDN

### Создание сервисного аккаунта

1. Создайте сервисный аккаунт
2. Назначьте роль `storage.editor`
3. Создайте статический ключ доступа
4. Сохраните `Access Key ID` и `Secret Access Key`

### Настройка CORS (опционально)

Если планируете загружать файлы напрямую из браузера:

```json
[
  {
    "AllowedOrigins": ["http://localhost:3000", "https://yourdomain.com"],
    "AllowedMethods": ["GET", "PUT", "POST", "DELETE"],
    "AllowedHeaders": ["*"],
    "MaxAgeSeconds": 3000
  }
]
```

### Настройка CDN (опционально)

1. Создайте CDN-ресурс в Yandex Cloud
2. Укажите ваш bucket как источник
3. Настройте доменное имя
4. Добавьте URL CDN в настройку `S3_PUBLIC_URL`

## Проверка работоспособности

```bash
# Health check
curl http://localhost:8000/storage/health

# Загрузка файла (требуется авторизация)
curl -X POST http://localhost:8000/storage/upload \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "file=@/path/to/file.jpg" \
  -F "is_public=false"

# Получение файла
curl http://localhost:8000/storage/file/{file_id} \
  -H "Authorization: Bearer YOUR_TOKEN"

# Удаление файла
curl -X DELETE http://localhost:8000/storage/file/{file_id} \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## Переменные окружения по средам

### development (.env)
```env
STORAGE_MODE=local
STORAGE_LOCAL_PATH=./storage
```

### staging (config/dev.env)
```env
STORAGE_MODE=s3
S3_ENDPOINT_URL=https://storage.yandexcloud.net
S3_BUCKET_NAME=staging-bucket
S3_ACCESS_KEY_ID=...
S3_SECRET_ACCESS_KEY=...
```

### production (config/prod.env)
```env
STORAGE_MODE=s3
S3_ENDPOINT_URL=https://storage.yandexcloud.net
S3_BUCKET_NAME=prod-bucket
S3_PUBLIC_URL=https://cdn.yourdomain.com
S3_ACCESS_KEY_ID=...
S3_SECRET_ACCESS_KEY=...
S3_PRESIGNED_URL_EXPIRATION=7200
STORAGE_MAX_FILE_SIZE=52428800  # 50MB
```

## Мониторинг

### Логи

Модуль использует `loguru` для логирования:
- Upload: `User {user_id} uploading file: {filename}`
- Get: `User {user_id} requesting file: {file_id}`
- Delete: `User {user_id} deleting file: {file_id}`
- Success: `File uploaded successfully: {file_id} ({filename})`

### Метрики

Рекомендуется отслеживать:
- Количество загрузок файлов
- Средний размер файлов
- Количество ошибок загрузки
- Использование хранилища

## Безопасность

### Рекомендации:

1. **Не храните секретные ключи в коде**
   - Используйте переменные окружения
   - Используйте секреты в CI/CD

2. **Ограничьте размер файлов**
   ```env
   STORAGE_MAX_FILE_SIZE=10485760  # 10MB
   ```

3. **Используйте приватные bucket'ы для чувствительных данных**
   ```env
   # Файлы будут доступны только через presigned URLs
   S3_PUBLIC_URL=  # оставьте пустым
   ```

4. **Настройте короткое время жизни presigned URLs**
   ```env
   S3_PRESIGNED_URL_EXPIRATION=1800  # 30 минут
   ```

5. **Используйте HTTPS**
   ```env
   S3_ENDPOINT_URL=https://storage.yandexcloud.net
   ```

## Troubleshooting

### Ошибка "Module not found: aioboto3"
```bash
poetry add aioboto3
# или
pip install aioboto3
```

### Ошибка "Access Denied" при работе с S3
- Проверьте правильность `S3_ACCESS_KEY_ID` и `S3_SECRET_ACCESS_KEY`
- Убедитесь, что у сервисного аккаунта есть права `storage.editor`

### Файлы не удаляются из хранилища
- Проверьте права доступа сервисного аккаунта
- Проверьте логи для более детальной информации

### Presigned URLs не работают
- Проверьте корректность `S3_ENDPOINT_URL`
- Убедитесь, что bucket существует
- Проверьте настройки CORS bucket'а

## Производительность

### Оптимизация:

1. **Используйте CDN для публичных файлов**
2. **Настройте кэширование в S3**
3. **Используйте multipart upload для больших файлов**
4. **Настройте connection pooling**

## Backup

### Локальное хранилище:
```bash
# Резервное копирование
tar -czf storage_backup_$(date +%Y%m%d).tar.gz ./storage
```

### Yandex Object Storage:
- Настройте версионирование bucket'а
- Используйте lifecycle policies для архивирования старых файлов
- Настройте репликацию в другой регион (опционально)

## Поддержка

При возникновении проблем:
1. Проверьте логи приложения
2. Проверьте health endpoint: `/storage/health`
3. Убедитесь, что все переменные окружения настроены правильно
4. Проверьте права доступа к хранилищу

