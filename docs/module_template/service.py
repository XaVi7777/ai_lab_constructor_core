"""Example service.py for a module."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import Item
from .schemas import ItemCreate, ItemUpdate


class ItemService:
    """Service for managing items."""

    def __init__(self, db: AsyncSession):
        """
        Initialize service.

        Args:
            db: Database session
        """
        self.db = db

    async def get_all(self) -> list[Item]:
        """
        Get all items.

        Returns:
            List of items
        """
        result = await self.db.execute(select(Item))
        return list(result.scalars().all())

    async def get_by_id(self, item_id: int) -> Item | None:
        """
        Get item by ID.

        Args:
            item_id: Item ID

        Returns:
            Item or None if not found
        """
        result = await self.db.execute(select(Item).where(Item.id == item_id))
        return result.scalar_one_or_none()

    async def create(self, data: ItemCreate, user_id: int) -> Item:
        """
        Create a new item.

        Args:
            data: Item creation data
            user_id: User ID creating the item

        Returns:
            Created item
        """
        item = Item(
            name=data.name,
            description=data.description,
            user_id=user_id,
        )
        self.db.add(item)
        await self.db.flush()
        await self.db.refresh(item)
        return item

    async def update(self, item_id: int, data: ItemUpdate, user_id: int) -> Item | None:
        """
        Update an item.

        Args:
            item_id: Item ID
            data: Update data
            user_id: User ID updating the item

        Returns:
            Updated item or None if not found
        """
        item = await self.get_by_id(item_id)

        if not item:
            return None

        # Update fields
        if data.name is not None:
            item.name = data.name
        if data.description is not None:
            item.description = data.description

        await self.db.flush()
        await self.db.refresh(item)
        return item

    async def delete(self, item_id: int, user_id: int) -> bool:
        """
        Delete an item.

        Args:
            item_id: Item ID
            user_id: User ID deleting the item

        Returns:
            True if deleted, False if not found
        """
        item = await self.get_by_id(item_id)

        if not item:
            return False

        await self.db.delete(item)
        await self.db.flush()
        return True
