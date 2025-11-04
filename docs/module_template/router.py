"""Example router.py for a module."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

# Try to import from core, fallback for standalone dev
try:
    from core.database import get_db
    from core.dependencies import get_current_user
except ImportError:
    # Fallback for standalone development
    async def get_db():
        yield None

    async def get_current_user():
        return {"id": 1, "email": "test@example.com"}

from .schemas import ItemCreate, ItemResponse
from .service import ItemService

# Create router instance (required!)
router = APIRouter()


@router.get("/", response_model=list[ItemResponse])
async def list_items(
    db: AsyncSession = Depends(get_db),
):
    """List all items."""
    service = ItemService(db)
    items = await service.get_all()
    return items


@router.get("/{item_id}", response_model=ItemResponse)
async def get_item(
    item_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get item by ID."""
    service = ItemService(db)
    item = await service.get_by_id(item_id)

    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Item not found"
        )

    return item


@router.post("/", response_model=ItemResponse, status_code=status.HTTP_201_CREATED)
async def create_item(
    data: ItemCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user),
):
    """Create a new item."""
    service = ItemService(db)
    item = await service.create(data, user_id=current_user.id)
    return item


@router.put("/{item_id}", response_model=ItemResponse)
async def update_item(
    item_id: int,
    data: ItemCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user),
):
    """Update an item."""
    service = ItemService(db)
    item = await service.update(item_id, data, user_id=current_user.id)

    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Item not found"
        )

    return item


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_item(
    item_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user),
):
    """Delete an item."""
    service = ItemService(db)
    deleted = await service.delete(item_id, user_id=current_user.id)

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Item not found"
        )
