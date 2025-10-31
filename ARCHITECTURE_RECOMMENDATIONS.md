# Architecture Recommendations

## Разделение Ответственности

### Текущая Ситуация
Core смешивает два типа модулей:
1. **SDK Adapters** - низкоуровневые адаптеры (OpenAI, Anthropic)
2. **Application Modules** - боты и агенты (Telegram, Onboarding)

### Рекомендация: Разделить на Микросервисы

```
┌─────────────────────────────────────┐
│       Frontend (Next.js)            │
└─────────────┬───────────────────────┘
              │ HTTP/WS
┌─────────────▼───────────────────────┐
│       Core API Service               │
│  - AI SDK Management                 │
│  - Conversation Storage              │
│  - Event Bus                         │
│  - REST API                          │
└─────────────┬───────────────────────┘
              │ Event Bus (Redis)
    ┌─────────┼─────────┬──────────┐
    │         │         │          │
┌───▼───┐ ┌──▼────┐ ┌──▼─────┐ ┌──▼────┐
│ T-Bot │ │ D-Bot │ │ Onbrd. │ │ Agent │
└───────┘ └───────┘ └────────┘ └───────┘
```

## Необходимые Изменения в Core

### 1. Добавить Conversation API

**Файл:** `interfaces/rest/conversations.py`

```python
# Эндпоинты для работы с разговорами
POST   /api/v1/conversations
GET    /api/v1/conversations/{id}
GET    /api/v1/conversations/{id}/messages
DELETE /api/v1/conversations/{id}
PATCH  /api/v1/conversations/{id}/metadata
```

### 2. Добавить WebSocket для Стриминга

**Файл:** `interfaces/rest/websocket.py`

```python
# Для стриминга ответов AI в реальном времени
WS /api/v1/chat/stream
```

### 3. Расширить Event Bus

**Файл:** `core/events.py`

Добавить стандартные события:
- `conversation.created`
- `conversation.updated`
- `message.sent`
- `message.received`
- `bot.connected`
- `bot.disconnected`

### 4. Добавить External Module Registry

**Файл:** `core/external_modules.py`

Регистрация внешних сервисов (ботов):
```python
class ExternalModule:
    name: str
    url: str  # http://onboarding-bot:8001
    health_endpoint: str
    capabilities: List[str]
```

### 5. Добавить Metadata к Conversations

**Файл:** `domain/entities/conversation.py`

```python
class Conversation:
    id: str
    metadata: Dict[str, Any]  # {"bot_name": "onboarding", "user_id": "123"}
    created_by: str  # "telegram_bot", "web_ui", etc.
```

## Структура Модуля-Бота

### Пример: ai_lab_onboarding_bot/

```
ai_lab_onboarding_bot/
├── main.py                 # Точка входа (FastAPI)
├── config.py               # Настройки (URL Core API)
├── bot/
│   ├── handlers.py        # Обработчики команд
│   ├── workflows/
│   │   ├── onboarding.py  # Сценарий онбординга
│   │   └── support.py     # Сценарий поддержки
│   └── state.py           # State machine
├── core_client/
│   ├── api_client.py      # HTTP клиент для Core
│   ├── event_consumer.py  # Подписка на события
│   └── models.py          # Pydantic модели
├── storage/
│   └── bot_data.py        # Локальное хранилище состояния бота
└── tests/
```

### Как Бот Взаимодействует с Core

```python
# core_client/api_client.py
class CoreAPIClient:
    def __init__(self, base_url: str, api_key: str):
        self.base_url = base_url
        self.api_key = api_key

    async def send_message(
        self,
        message: str,
        conversation_id: str,
        metadata: dict
    ) -> AIResponse:
        """Отправка сообщения в Core для обработки AI"""
        response = await httpx.post(
            f"{self.base_url}/api/v1/chat",
            json={
                "message": message,
                "conversation_id": conversation_id,
                "sdk_name": "openai",
                "metadata": metadata
            },
            headers={"Authorization": f"Bearer {self.api_key}"}
        )
        return response.json()

    async def create_conversation(self, metadata: dict) -> str:
        """Создание нового разговора"""
        response = await httpx.post(
            f"{self.base_url}/api/v1/conversations",
            json={"metadata": metadata}
        )
        return response.json()["id"]

    async def subscribe_to_events(self, event_types: List[str]):
        """Подписка на события через WebSocket"""
        async with websockets.connect(
            f"{self.base_url}/api/v1/events/stream"
        ) as ws:
            await ws.send(json.dumps({
                "action": "subscribe",
                "events": event_types
            }))
            async for message in ws:
                yield json.loads(message)
```

## Frontend (Next.js) Integration

### API Client

```typescript
// lib/api-client.ts
class CoreAPIClient {
  constructor(private baseURL: string) {}

  async chat(message: string, conversationId?: string) {
    const response = await fetch(`${this.baseURL}/api/v1/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message, conversation_id: conversationId })
    });
    return response.json();
  }

  async getConversations() {
    const response = await fetch(`${this.baseURL}/api/v1/conversations`);
    return response.json();
  }

  async getModuleStatus() {
    const response = await fetch(`${this.baseURL}/api/v1/modules`);
    return response.json();
  }
}
```

### WebSocket для Стриминга

```typescript
// lib/use-chat-stream.ts
function useChatStream(conversationId: string) {
  const [messages, setMessages] = useState([]);

  useEffect(() => {
    const ws = new WebSocket(
      `ws://localhost:8000/api/v1/chat/stream?conversation_id=${conversationId}`
    );

    ws.onmessage = (event) => {
      const chunk = JSON.parse(event.data);
      setMessages(prev => [...prev, chunk]);
    };

    return () => ws.close();
  }, [conversationId]);

  return messages;
}
```

## Event Bus Архитектура

### События от Core

```python
# Core публикует в Redis Streams
{
  "type": "conversation.created",
  "payload": {
    "conversation_id": "uuid",
    "created_by": "web_ui",
    "metadata": {}
  },
  "timestamp": "2024-01-01T00:00:00Z"
}

{
  "type": "message.sent",
  "payload": {
    "conversation_id": "uuid",
    "message_id": "uuid",
    "role": "assistant",
    "content": "Hello!"
  }
}
```

### События от Ботов

```python
# Боты публикуют события
{
  "type": "bot.user_onboarded",
  "payload": {
    "bot_name": "onboarding",
    "user_id": "telegram:123456",
    "conversation_id": "uuid",
    "completed_steps": ["welcome", "profile", "preferences"]
  }
}

{
  "type": "bot.command_received",
  "payload": {
    "bot_name": "telegram",
    "command": "/start",
    "user_id": "123456"
  }
}
```

## Deployment Strategy

### Docker Compose для Development

```yaml
# docker-compose.yml
version: '3.8'

services:
  postgres:
    image: postgres:15
    ports: ["5432:5432"]

  redis:
    image: redis:7
    ports: ["6379:6379"]

  core:
    build: ./ai_lab_constructor_core
    ports: ["8000:8000"]
    depends_on: [postgres, redis]
    environment:
      - DATABASE_URL=postgresql://...
      - REDIS_URL=redis://...

  onboarding-bot:
    build: ./ai_lab_onboarding_bot
    ports: ["8001:8001"]
    depends_on: [core]
    environment:
      - CORE_API_URL=http://core:8000
      - CORE_API_KEY=secret

  telegram-bot:
    build: ./ai_lab_telegram_bot
    ports: ["8002:8002"]
    depends_on: [core]
    environment:
      - CORE_API_URL=http://core:8000
      - TELEGRAM_TOKEN=...

  frontend:
    build: ./ai_lab_frontend
    ports: ["3000:3000"]
    environment:
      - NEXT_PUBLIC_API_URL=http://localhost:8000
```

### Kubernetes для Production

```yaml
# kubernetes/core-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ai-lab-core
spec:
  replicas: 3
  selector:
    matchLabels:
      app: ai-lab-core
  template:
    spec:
      containers:
      - name: core
        image: ai-lab-core:latest
        ports:
        - containerPort: 8000
        env:
        - name: REDIS_URL
          valueFrom:
            secretKeyRef:
              name: ai-lab-secrets
              key: redis-url
```

## Security Considerations

### 1. API Authentication

Добавить в Core:
```python
# core/auth.py
class APIKeyAuth:
    async def verify_api_key(self, api_key: str) -> bool:
        # Проверка API ключа для внешних модулей
        pass
```

### 2. Rate Limiting

```python
# interfaces/rest/middleware.py
@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    # Ограничение запросов от ботов
    pass
```

### 3. Event Bus Security

- Каждый бот имеет свой consumer group
- События подписываются по паттернам
- Логирование всех событий для аудита

## Migration Path

### Этап 1: Подготовка Core (1-2 недели)
- [ ] Добавить Conversation API
- [ ] Добавить WebSocket endpoints
- [ ] Расширить Event Bus
- [ ] Добавить External Module Registry
- [ ] API Key authentication

### Этап 2: Первый Бот (1 неделя)
- [ ] Создать ai_lab_onboarding_bot как отдельный сервис
- [ ] Реализовать CoreAPIClient
- [ ] Реализовать Event Consumer
- [ ] Протестировать интеграцию

### Этап 3: Frontend (1-2 недели)
- [ ] API Client для Next.js
- [ ] WebSocket integration
- [ ] Управление разговорами
- [ ] Dashboard для модулей

### Этап 4: Остальные Боты
- [ ] Telegram Bot
- [ ] Discord Bot
- [ ] Другие модули

## Примеры Использования

### Сценарий 1: Пользователь пишет в Telegram

```
1. User → Telegram Bot: /start
2. Telegram Bot → Core API: POST /conversations (metadata: telegram_id)
3. Core API → Telegram Bot: conversation_id
4. User → Telegram Bot: "Привет"
5. Telegram Bot → Core API: POST /chat (message, conversation_id)
6. Core API → OpenAI: request
7. OpenAI → Core API: response
8. Core API → Event Bus: message.sent event
9. Core API → Telegram Bot: AI response
10. Telegram Bot → User: AI response
```

### Сценарий 2: Пользователь в Web UI

```
1. User → Next.js: открывает чат
2. Next.js → Core API: GET /conversations
3. Core API → Next.js: список разговоров
4. User → Next.js: пишет сообщение
5. Next.js → Core API WebSocket: send message
6. Core API → OpenAI: request
7. OpenAI → Core API → Next.js WebSocket: streaming response
8. Next.js → User: отображение streaming ответа
```

## Дополнительные Рекомендации

### Мониторинг
- Prometheus metrics в Core
- Health checks для всех модулей
- Tracing с OpenTelemetry

### Логирование
- Централизованное логирование (ELK/Loki)
- Correlation ID для трейсинга запросов
- Structured logging везде

### Тестирование
- Contract testing между Core и модулями
- E2E тесты для критических сценариев
- Load testing для Core API

### Documentation
- OpenAPI спецификация для Core API
- AsyncAPI для Event Bus
- SDK примеры для создания новых модулей
