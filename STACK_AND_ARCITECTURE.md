# 🧠 Python Core Framework для AI SDK и Chat Modules

Цель — создать **ядро приложения (Core App)** на Python, которое управляет:
- подключаемыми модулями (SDK нейросетей, плагинами, агентами);
- чат-ботами (Telegram, Discord, Web, API);
- общим API для взаимодействия с внешними системами.

---

## 🧩 Архитектура

### 🔹 Общая схема

```
                        ┌──────────────────────┐
                        │   Web / CLI / Bot UI │
                        └──────────┬───────────┘
                                   │
                         HTTP/gRPC/WebSocket
                                   │
                    ┌──────────────┴──────────────┐
                    │         Core API Layer       │
                    │  (FastAPI + Dependency DI)   │
                    └──────────────┬──────────────┘
                                   │
                  ┌────────────────┴────────────────┐
                  │                                 │
        ┌─────────▼────────┐             ┌──────────▼─────────┐
        │   Module Manager │             │     Event Bus       │
        │  (Dynamic SDKs)  │             │ (Async Messaging)   │
        └─────────┬────────┘             └──────────┬─────────┘
                  │                                 │
       ┌──────────▼─────────┐          ┌────────────▼──────────┐
       │ AI Connectors/SDKs │          │ State Store / Cache    │
       │ (OpenAI, Anthropic,│          │ (Redis / PostgreSQL)   │
       │  Ollama, etc.)     │          └────────────────────────┘
       └────────────────────┘
```

---

## 🧱 Архитектурный паттерн

Используется **гексагональная (Hexagonal / Ports & Adapters)** архитектура  
с плагинной системой и событийным обменом.

### 💡 Преимущества

- Слабая связность и высокая расширяемость  
- Подключение новых SDK без изменения ядра  
- Простая тестируемость (моки адаптеров)  
- Совместимость с asyncio и event-driven подходом  

### 📂 Структура проекта

```
core_app/
├── domain/               # Доменные сущности и бизнес-логика
│   ├── entities/
│   ├── services/
│   └── value_objects/
│
├── application/          # Use cases и сценарии
│   ├── chat_orchestrator.py
│   ├── module_manager.py
│   └── ai_router.py
│
├── infrastructure/       # Реализации адаптеров и SDK
│   ├── storage/
│   │   ├── postgres_repository.py
│   │   └── redis_cache.py
│   ├── sdk_adapters/
│   │   ├── openai_adapter.py
│   │   ├── anthropic_adapter.py
│   │   └── ollama_adapter.py
│   └── event_bus/
│       └── redis_bus.py
│
├── interfaces/           # API и внешние интерфейсы
│   ├── rest/
│   │   └── fastapi_app.py
│   ├── cli/
│   │   └── commands.py
│   └── bots/
│       └── telegram_adapter.py
│
├── modules/              # Подключаемые плагины (внешние SDK)
│   ├── sdk_openai/
│   ├── sdk_claude/
│   └── sdk_local_llm/
│
├── core/
│   ├── registry.py       # Регистрация SDK и плагинов
│   ├── loader.py         # Dynamic import + validation
│   ├── events.py         # Event bus API
│   └── settings.py
│
└── main.py               # Точка входа
```

---

## ⚙️ Технологический стек

| Компонент | Инструмент | Назначение |
|------------|-------------|-------------|
| **Язык / Среда** | Python 3.11+ | Современные async-фичи, аннотации типов |
| **API фреймворк** | FastAPI | Быстрый, асинхронный, OpenAPI документация |
| **DI / Конфигурации** | Pydantic Settings | Централизованное управление зависимостями и конфигами |
| **Асинхронность** | asyncio | Параллельная работа с AI SDK |
| **Модульность** | importlib | Динамическая загрузка SDK и плагинов |
| **Очереди / Event bus** | Redis Streams | Асинхронное взаимодействие между модулями |
| **Хранилище данных** | PostgreSQL + SQLAlchemy 2 + Alembic | Основное БД-хранилище |
| **Кэш / Контекст** | Redis | Хранение состояний и быстрых данных |
| **Логирование / Мониторинг** | loguru + Prometheus + Grafana | Наблюдение и алертинг |
| **Тестирование** | pytest + httpx | Интеграционные async-тесты |
| **Документация** | FastAPI Docs + MkDocs | Автоматическая генерация API-спецификаций |
| **CI/CD** | GitHub Actions | Тесты, сборки и деплой |
| **Упаковка** | Docker + Poetry | Контейнеризация и управление зависимостями |

---

## 🧩 Подключаемые модули (из Git)

Каждый модуль хранится **в отдельном Git-репозитории** и подключается в ядро динамически.

### 📦 Пример `module.yaml`

```yaml
name: openai_sdk
version: 1.0
entrypoint: sdk:OpenAIClient
repository: git@github.com:org/sdk-openai.git
dependencies:
  - openai
capabilities:
  - text_generation
  - embeddings
```

### 🔗 Подключение модуля из Git

1. Добавьте URL репозитория в `modules.json`:
   ```json
   {
     "modules": [
       {
         "name": "openai_sdk",
         "repo": "git@github.com:org/sdk-openai.git",
         "branch": "main"
       }
     ]
   }
   ```

2. Запустите команду загрузки модулей:
   ```bash
   python core/loader.py --sync-modules
   ```

3. После клонирования модуль автоматически регистрируется через `core/registry.py`.

4. В API он будет доступен по имени:
   ```python
   from core.registry import sdk_registry

   llm = sdk_registry.get("openai_sdk")
   response = await llm.generate("Hello!")
   ```

---

## 🧰 DevOps и упаковка

| Инструмент | Назначение |
|-------------|-------------|
| Docker + Docker Compose | Контейнеризация модулей и сервисов |
| Poetry | Управление зависимостями и сборкой пакетов |
| GitHub Actions | CI/CD пайплайн |
| pre-commit + Ruff + Mypy | Проверки качества кода и типизация |

---

## 🚀 Возможное развитие

1. **Web UI** (React + Tailwind) для управления модулями  
2. **Plugin Store** для установки SDK из внешних Git-репозиториев  
3. **Agent Manager** для оркестрации взаимодействий между агентами  
4. **Интеграция с Telegram/Discord** через адаптеры
