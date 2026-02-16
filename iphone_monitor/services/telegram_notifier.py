from aiogram import Bot

from iphone_monitor.config.settings import settings
from iphone_monitor.utils.logger import logger


class TelegramNotifier:
    def __init__(self):
        self._bot: Bot | None = None

    def _get_bot(self) -> Bot:
        if self._bot is None:
            self._bot = Bot(token=settings.telegram_bot_token)
        return self._bot

    async def send_deal_notification(
        self,
        title: str,
        price: int,
        avg_price: float,
        url: str,
        description: str | None = None,
        seller_telegram: str | None = None,
        source_group: str | None = None,
        published_at: str | None = None,
    ) -> bool:
        saving = avg_price - price
        saving_pct = (saving / avg_price) * 100

        lines = [
            "\U0001f525 ВЫГОДНОЕ ПРЕДЛОЖЕНИЕ!",
            "",
            f"\U0001f4f1 {title}",
            f"\U0001f4b0 Цена: {price:,} GEL",
            f"\U0001f4ca Средняя цена: {avg_price:,.0f} GEL",
            f"\U0001f4b8 Выгода: {saving:,.0f} GEL (-{saving_pct:.1f}%)",
        ]

        if description:
            lines.append("")
            lines.append(f"\U0001f4dd Описание:\n{description}")

        if seller_telegram:
            lines.append(f"\n\U0001f464 Продавец: {seller_telegram}")

        if source_group:
            lines.append(f"\U0001f4cd Источник: {source_group}")

        if published_at:
            lines.append(f"\U0001f4c5 Опубликовано: {published_at}")

        lines.append(f"\n\U0001f517 Ссылка: {url}")

        message = "\n".join(lines)

        try:
            bot = self._get_bot()
            await bot.send_message(
                chat_id=settings.telegram_chat_id,
                text=message,
            )
            logger.info(f"Notification sent for: {title}")
            return True
        except Exception as e:
            logger.error(f"Failed to send notification: {e}")
            return False

    async def close(self):
        if self._bot:
            await self._bot.session.close()
            self._bot = None
