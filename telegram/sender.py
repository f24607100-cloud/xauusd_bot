import logging

from aiogram import Bot
from aiogram.enums import ParseMode
from aiogram.client.session.aiohttp import AiohttpSession

from config.settings import settings
from telegram.formatter import format_signal_card

logger = logging.getLogger(__name__)


async def send_signal(signal_data: dict) -> bool:
    """
    Format and send a signal card to the configured Telegram channel.
    """
    if not settings.TELEGRAM_BOT_TOKEN or not settings.TELEGRAM_CHANNEL_ID:
        logger.warning("Telegram not configured — skipping send")
        return False

    try:
        # Configure session with proxy if needed
        session = None
        if settings.TELEGRAM_PROXY_URL:
            logger.info("Using Telegram proxy: %s", settings.TELEGRAM_PROXY_URL)
            session = AiohttpSession(proxy=settings.TELEGRAM_PROXY_URL)

        bot = Bot(token=settings.TELEGRAM_BOT_TOKEN, session=session)
        message = format_signal_card(signal_data)

        await bot.send_message(
            chat_id=settings.TELEGRAM_CHANNEL_ID,
            text=message,
            parse_mode=ParseMode.MARKDOWN_V2,
        )
        logger.info("Signal sent to Telegram channel %s", settings.TELEGRAM_CHANNEL_ID)

        await bot.session.close()
        return True

    except Exception as e:
        logger.error("Failed to send Telegram message: %s", e)
        return False
