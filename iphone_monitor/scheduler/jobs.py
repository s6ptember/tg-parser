from iphone_monitor.config.settings import settings
from iphone_monitor.database import repository
from iphone_monitor.parsers.detail_parser import DetailParser
from iphone_monitor.parsers.listing_parser import ListingParser
from iphone_monitor.services import model_detector, price_analyzer
from iphone_monitor.services.telegram_notifier import TelegramNotifier
from iphone_monitor.utils.http_client import HttpClient
from iphone_monitor.utils.logger import logger


async def daily_full_parse():
    logger.info("Starting daily full parse")
    http_client = HttpClient()
    listing_parser = ListingParser(http_client)

    try:
        all_ads = []
        for page in range(1, settings.pages_to_parse + 1):
            try:
                ads = await listing_parser.parse_page(page)
                all_ads.extend(ads)
            except Exception as e:
                logger.error(f"Failed to parse page {page}: {e}")
                continue

        logger.info(f"Total ads parsed: {len(all_ads)}")

        saved_count = 0
        for ad_preview in all_ads:
            existing = await repository.get_ad_by_slug(ad_preview.slug)
            if existing:
                continue

            model, storage = model_detector.detect(ad_preview.title)
            url = f"{settings.base_url}/tbilisi/ad/{ad_preview.slug}"

            await repository.create_ad(
                slug=ad_preview.slug,
                url=url,
                title=ad_preview.title,
                price=ad_preview.price,
                model=model,
                storage=storage,
                image_url=ad_preview.image_url,
            )
            saved_count += 1

        logger.info(f"Saved {saved_count} new ads")

        # Calculate and save average prices
        all_db_ads = await repository.get_all_ads_with_price()
        averages = await price_analyzer.calculate_averages(all_db_ads)
        await repository.save_average_prices(averages)

        logger.info("Daily full parse completed")
    except Exception as e:
        logger.error(f"Daily full parse failed: {e}")
    finally:
        await http_client.close()


async def monitor_new_ads():
    logger.info("Starting monitor check")
    http_client = HttpClient()
    listing_parser = ListingParser(http_client)
    detail_parser = DetailParser(http_client)
    notifier = TelegramNotifier()

    try:
        ads = await listing_parser.parse_page(1)
        new_deals = 0

        for ad_preview in ads:
            existing = await repository.get_ad_by_slug(ad_preview.slug)
            if existing:
                continue

            model, storage = model_detector.detect(ad_preview.title)
            if not model or ad_preview.price is None:
                # Save but skip deal check
                url = f"{settings.base_url}/tbilisi/ad/{ad_preview.slug}"
                await repository.create_ad(
                    slug=ad_preview.slug,
                    url=url,
                    title=ad_preview.title,
                    price=ad_preview.price,
                    model=model,
                    storage=storage,
                    image_url=ad_preview.image_url,
                )
                continue

            is_deal, avg_price = await price_analyzer.is_good_deal(model, ad_preview.price)

            if is_deal and avg_price is not None:
                # Parse detail page for full info
                detail = await detail_parser.parse(ad_preview.slug)

                storage_text = f" {storage}" if storage else ""
                title_text = f"{model}{storage_text}"

                sent = await notifier.send_deal_notification(
                    title=title_text,
                    price=ad_preview.price,
                    avg_price=avg_price,
                    url=f"{settings.base_url}/tbilisi/ad/{ad_preview.slug}",
                    description=detail.description if detail else None,
                    seller_telegram=detail.seller_telegram if detail else None,
                    source_group=detail.source_group if detail else None,
                    published_at=detail.published_at if detail else None,
                )

                await repository.create_ad(
                    slug=ad_preview.slug,
                    url=f"{settings.base_url}/tbilisi/ad/{ad_preview.slug}",
                    title=ad_preview.title,
                    price=ad_preview.price,
                    model=model,
                    storage=storage,
                    description=detail.description if detail else None,
                    seller_telegram=detail.seller_telegram if detail else None,
                    source_group=detail.source_group if detail else None,
                    image_url=ad_preview.image_url,
                    is_notified=sent,
                )
                new_deals += 1
            else:
                url = f"{settings.base_url}/tbilisi/ad/{ad_preview.slug}"
                await repository.create_ad(
                    slug=ad_preview.slug,
                    url=url,
                    title=ad_preview.title,
                    price=ad_preview.price,
                    model=model,
                    storage=storage,
                    image_url=ad_preview.image_url,
                )

        logger.info(f"Monitor check done: {new_deals} deals found")
    except Exception as e:
        logger.error(f"Monitor check failed: {e}")
    finally:
        await http_client.close()
        await notifier.close()
