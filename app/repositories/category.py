import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models.domain import Category, Message


class CategoryRepository:
    """Репозиторий для работы с ИИ-категориями (папками)."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_or_create_by_name(self, name: str) -> Category:
        """Ищет категорию по имени или создает новую."""
        stmt = select(Category).where(Category.name == name)
        result = await self.session.execute(stmt)
        category = result.scalar_one_or_none()

        if not category:
            category = Category(name=name, description="Сгенерировано AI")
            self.session.add(category)
            await self.session.commit()
            await self.session.refresh(category)

        return category

    async def get_all(self) -> list[Category]:
        """Возвращает список всех созданных папок."""
        stmt = select(Category).order_by(Category.name)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_messages_by_category(
        self, category_id: uuid.UUID, limit: int = 50
    ) -> list[Message]:
        """Возвращает только ПОЛЕЗНЫЕ сообщения из выбранной папки."""
        stmt = (
            select(Message)
            .where(
                Message.category_id == category_id,
                Message.is_useful == True,  # Игнорируем отфильтрованный флуд
            )
            .order_by(Message.source_created_at.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())