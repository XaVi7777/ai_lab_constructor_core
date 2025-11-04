# Module Template

This template shows how to create a new module for AI Lab Constructor Core.

## Module Structure

Each module should have the following structure:

```
your-module/
├── README.md              # Module documentation
├── router.py             # FastAPI router (required)
├── models.py             # SQLAlchemy models (optional)
├── schemas.py            # Pydantic schemas (optional)
├── service.py            # Business logic (optional)
├── dependencies.py       # FastAPI dependencies (optional)
├── exceptions.py         # Module-specific exceptions (optional)
├── requirements.txt      # Module dependencies (optional)
└── __init__.py          # Package init
```

## Required Files

### 1. `router.py` (Required)

This file **must** export a FastAPI `APIRouter` instance named `router`:

```python
from fastapi import APIRouter

router = APIRouter()

@router.get("/")
async def get_items():
    return {"message": "Hello from module"}

@router.post("/")
async def create_item(data: dict):
    return {"created": data}
```

### 2. `models.py` (Optional)

If your module needs database models, create them here:

```python
from sqlalchemy import String, Integer
from sqlalchemy.orm import Mapped, mapped_column

# Import Base from core - make sure core is accessible
try:
    from core.database import Base
except ImportError:
    # Fallback for standalone development
    from sqlalchemy.orm import declarative_base
    Base = declarative_base()

class YourModel(Base):
    __tablename__ = "your_table"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
```

### 3. `schemas.py` (Optional)

Pydantic schemas for request/response validation:

```python
from pydantic import BaseModel

class ItemCreate(BaseModel):
    name: str
    description: str | None = None

class ItemResponse(BaseModel):
    id: int
    name: str
    description: str | None = None

    model_config = {"from_attributes": True}
```

### 4. `service.py` (Optional)

Business logic layer:

```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

class YourService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_items(self):
        result = await self.db.execute(select(YourModel))
        return result.scalars().all()
```

## Module Configuration

Add your module to `modules/modules.yaml`:

```yaml
modules:
  - name: your_module_name
    repository: "https://github.com/your-org/your-module.git"
    branch: "main"
    version: "1.0.0"
    enabled: true
```

Or for local development:

```yaml
modules:
  - name: your_module_name
    local_path: "../your-module-repo"
    version: "1.0.0"
    enabled: true
```

## Dependencies

If your module has additional dependencies, create `requirements.txt`:

```txt
httpx==0.25.0
pydantic==2.5.0
```

The core loader will automatically install these dependencies.

## Database Migrations

If your module adds database models:

1. Models will be auto-discovered by Alembic
2. Create migration in the core project:
   ```bash
   alembic revision --autogenerate -m "Add your_module tables"
   alembic upgrade head
   ```

## Testing Your Module

Create a test repository:

```bash
mkdir test-module
cd test-module
```

Create `router.py`:

```python
from fastapi import APIRouter

router = APIRouter()

@router.get("/")
async def root():
    return {"module": "test", "status": "working"}
```

Test locally:

```yaml
# In core's modules/modules.yaml
modules:
  - name: test
    local_path: "../test-module"
    version: "1.0.0"
    enabled: true
```

Start the core application and check:
- Swagger docs: http://localhost:8000/docs
- Your endpoint: http://localhost:8000/api/v1/test/

## Best Practices

1. **Keep modules focused** - Each module should handle one domain area
2. **Use dependency injection** - Leverage FastAPI's `Depends()`
3. **Follow core patterns** - Use same structure as core (schemas, services, etc.)
4. **Document your API** - Add docstrings and examples
5. **Type hints** - Use type hints everywhere for better IDE support
6. **Error handling** - Use core's exception classes when possible

## Example Modules

Check these example module repositories:
- `ai-lab-auth` - Authentication module
- `ai-lab-ai-chat` - AI chat module with WebSocket support
- `ai-lab-users` - User management module
