from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from iphone_monitor.config.settings import settings
from iphone_monitor.database.models import Ad, AveragePrice, Base
from iphone_monitor.utils.logger import logger

engine = create_async_engine(settings.database_url, echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database initialized")


async def get_ad_by_slug(slug: str) -> Ad | None:
    async with async_session() as session:
        result = await session.execute(select(Ad).where(Ad.slug == slug))
        return result.scalar_one_or_none()


async def create_ad(
    slug: str,
    url: str,
    title: str,
    price: int | None = None,
    model: str | None = None,
    storage: str | None = None,
    description: str | None = None,
    seller_telegram: str | None = None,
    source_group: str | None = None,
    image_url: str | None = None,
    published_at: datetime | None = None,
    is_notified: bool = False,
) -> Ad:
    async with async_session() as session:
        ad = Ad(
            slug=slug,
            url=url,
            title=title,
            price=price,
            model=model,
            storage=storage,
            description=description,
            seller_telegram=seller_telegram,
            source_group=source_group,
            image_url=image_url,
            published_at=published_at,
            is_notified=is_notified,
        )
        session.add(ad)
        await session.commit()
        await session.refresh(ad)
        logger.debug(f"Created ad: {slug}")
        return ad


async def save_average_prices(averages: dict[str, dict]):
    async with async_session() as session:
        for model_name, data in averages.items():
            result = await session.execute(
                select(AveragePrice).where(
                    AveragePrice.model == model_name,
                    AveragePrice.storage == data.get("storage"),
                )
            )
            existing = result.scalar_one_or_none()

            if existing:
                existing.avg_price = data["avg_price"]
                existing.min_price = data["min_price"]
                existing.max_price = data["max_price"]
                existing.sample_count = data["sample_count"]
                existing.calculated_at = datetime.utcnow()
            else:
                avg = AveragePrice(
                    model=model_name,
                    storage=data.get("storage"),
                    avg_price=data["avg_price"],
                    min_price=data["min_price"],
                    max_price=data["max_price"],
                    sample_count=data["sample_count"],
                )
                session.add(avg)

        await session.commit()
    logger.info(f"Saved average prices for {len(averages)} models")


async def get_average_price(model: str) -> AveragePrice | None:
    async with async_session() as session:
        result = await session.execute(
            select(AveragePrice).where(AveragePrice.model == model)
        )
        return result.scalar_one_or_none()


async def get_all_ads_with_price() -> list[Ad]:
    async with async_session() as session:
        result = await session.execute(
            select(Ad).where(Ad.price.isnot(None), Ad.model.isnot(None))
        )
        return list(result.scalars().all())
