from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Float, Index, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class Ad(Base):
    __tablename__ = "ads"

    id = Column(Integer, primary_key=True, autoincrement=True)
    slug = Column(String, unique=True, nullable=False)
    url = Column(String, nullable=False)
    title = Column(String, nullable=False)
    price = Column(Integer, nullable=True)
    model = Column(String, nullable=True)
    storage = Column(String, nullable=True)
    description = Column(Text, nullable=True)
    seller_telegram = Column(String, nullable=True)
    source_group = Column(String, nullable=True)
    image_url = Column(String, nullable=True)
    published_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    is_notified = Column(Boolean, default=False)

    __table_args__ = (
        Index("idx_ads_slug", "slug"),
        Index("idx_ads_model", "model"),
        Index("idx_ads_price", "price"),
        Index("idx_ads_created", "created_at"),
    )


class AveragePrice(Base):
    __tablename__ = "average_prices"

    id = Column(Integer, primary_key=True, autoincrement=True)
    model = Column(String, nullable=False)
    storage = Column(String, nullable=True)
    avg_price = Column(Float, nullable=False)
    min_price = Column(Integer, nullable=True)
    max_price = Column(Integer, nullable=True)
    sample_count = Column(Integer, nullable=False)
    calculated_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index("idx_avg_model", "model"),
    )
