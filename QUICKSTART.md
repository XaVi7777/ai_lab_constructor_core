# Quick Start Guide

Быстрый старт для AI Lab Constructor Core с динамической загрузкой модулей.

## 🚀 Запуск за 5 минут

### 1. Установка зависимостей

```bash
# Установка Poetry (если еще не установлен)
curl -sSL https://install.python-poetry.org | python3 -

# Установка зависимостей проекта
poetry install
```

### 2. Настройка окружения

```bash
# Копируем пример конфигурации
cp .env.example .env

# Для разработки можно использовать готовый dev конфиг
cp config/dev.env .env
```

### 3. Запуск сервисов (Docker)

```bash
# Запускаем PostgreSQL и Redis
docker-compose up -d postgres redis

# Проверяем что сервисы запустились
docker-compose ps
```

### 4. Применение миграций

```bash
# Создаем таблицы в базе данных
poetry run alembic upgrade head
```

### 5. Запуск приложения

```bash
# Запуск в режиме разработки
poetry run uvicorn main:app --reload

# Или через Makefile
make dev
```

### 6. Проверка

Откройте в браузере:

- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

## 📦 Создание первого модуля

### Вариант 1: Локальный модуль для тестирования

```bash
# Создаем директорию для модуля
mkdir -p ../test-module

# Создаем router.py
cat > ../test-module/router.py << 'EOF'
from fastapi import APIRouter

router = APIRouter()

@router.get("/")
async def hello():
    return {"message": "Hello from test module!", "status": "working"}

@router.get("/info")
async def info():
    return {
        "module": "test-module",
        "version": "1.0.0",
        "description": "My first module"
    }
EOF
```

Добавляем в `modules/modules.yaml`:

```yaml
modules:
  - name: test
    local_path: "../test-module"
    version: "1.0.0"
    enabled: true
```

Перезапускаем приложение:

```bash
# Ctrl+C чтобы остановить
make dev
```

Проверяем:
- http://localhost:8000/api/v1/test/
- http://localhost:8000/api/v1/test/info

### Вариант 2: Модуль из Git репозитория

```bash
# 1. Создаем новый репозиторий на GitHub
# 2. Создаем модуль локально
mkdir my-module
cd my-module
git init

# 3. Создаем router.py
cat > router.py << 'EOF'
from fastapi import APIRouter

router = APIRouter()

@router.get("/")
async def root():
    return {"module": "my-module", "status": "active"}
EOF

# 4. Коммитим и пушим
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/YOUR-USERNAME/my-module.git
git push -u origin main

# 5. Добавляем в core's modules.yaml
```

```yaml
modules:
  - name: my_module
    repository: "https://github.com/YOUR-USERNAME/my-module.git"
    branch: "main"
    version: "1.0.0"
    enabled: true
```

## 🔧 Полезные команды

```bash
# Установка всех зависимостей
make install

# Запуск dev сервера
make dev

# Запуск тестов
make test

# Форматирование кода
make format

# Линтинг
make lint

# Создание миграции
make migration

# Применение миграций
make migrate

# Docker команды
make docker-up        # Запуск всех сервисов
make docker-down      # Остановка сервисов
make docker-logs      # Просмотр логов
```

## 🎯 Следующие шаги

1. **Изучите шаблон модуля**: `docs/module_template/README.md`
2. **Создайте свой первый модуль** с моделями и сервисами
3. **Добавьте тесты** для модуля
4. **Прочитайте STACK.md** для понимания архитектуры

## 📚 Структура модуля

Минимальная структура модуля:

```
my-module/
├── router.py          # Обязательно! FastAPI router
├── models.py          # SQLAlchemy модели (опционально)
├── schemas.py         # Pydantic схемы (опционально)
├── service.py         # Бизнес-логика (опционально)
└── README.md          # Документация
```

Пример `router.py`:

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

try:
    from core.database import get_db
except ImportError:
    async def get_db():
        yield None

router = APIRouter()

@router.get("/")
async def list_items(db: AsyncSession = Depends(get_db)):
    return {"items": []}

@router.post("/")
async def create_item(data: dict, db: AsyncSession = Depends(get_db)):
    return {"created": data}
```

## 🐛 Troubleshooting

### Модуль не загружается

1. Проверьте `modules/modules.yaml` на ошибки синтаксиса
2. Убедитесь что в модуле есть `router.py` с экспортом `router`
3. Проверьте логи: `docker-compose logs app`

### Ошибка подключения к БД

```bash
# Проверьте что PostgreSQL запущен
docker-compose ps postgres

# Проверьте переменные окружения
cat .env | grep DATABASE_URL

# Пересоздайте базу
docker-compose down
docker-compose up -d postgres
poetry run alembic upgrade head
```

### Ошибка подключения к Redis

```bash
# Проверьте что Redis запущен
docker-compose ps redis

# Перезапустите Redis
docker-compose restart redis
```

## 🎓 Примеры модулей

Посмотрите примеры в `docs/module_template/`:

- `router.py` - Роутер с CRUD операциями
- `models.py` - SQLAlchemy модели
- `schemas.py` - Pydantic схемы
- `service.py` - Сервисный слой

## 📖 Дополнительная документация

- [README.md](README.md) - Полная документация
- [STACK.md](STACK.md) - Описание стека и архитектуры
- [Module Template](docs/module_template/README.md) - Руководство по созданию модулей

---

**Готово! Теперь вы можете создавать модули и масштабировать приложение** 🚀
