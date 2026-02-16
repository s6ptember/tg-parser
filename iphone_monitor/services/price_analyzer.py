import statistics
from collections import defaultdict

from iphone_monitor.config.settings import settings
from iphone_monitor.database import repository
from iphone_monitor.database.models import Ad
from iphone_monitor.utils.logger import logger


async def calculate_averages(ads: list[Ad]) -> dict[str, dict]:
    by_model: dict[str, list[int]] = defaultdict(list)

    for ad in ads:
        if ad.model and ad.price:
            by_model[ad.model].append(ad.price)

    averages = {}
    for model, prices in by_model.items():
        if len(prices) >= settings.min_samples_for_average:
            averages[model] = {
                "avg_price": statistics.mean(prices),
                "min_price": min(prices),
                "max_price": max(prices),
                "sample_count": len(prices),
            }

    logger.info(f"Calculated averages for {len(averages)} models from {len(ads)} ads")
    return averages


async def is_good_deal(model: str, price: int) -> tuple[bool, float | None]:
    avg = await repository.get_average_price(model)
    if avg is None:
        return False, None

    threshold = 1 - settings.price_threshold_percent / 100
    is_deal = price <= avg.avg_price * threshold
    return is_deal, avg.avg_price
