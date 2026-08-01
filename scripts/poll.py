"""
Long-polling runner — a webhook-free way to run Atlas AI locally (e.g.
behind NAT / no public HTTPS URL, which Telegram webhooks require).

Usage:
    python -m scripts.poll

Leave TELEGRAM_WEBHOOK_URL unset in .env when using this mode. Do not
run this at the same time as the FastAPI webhook server against the same
bot token — Telegram will reject having both a webhook and getUpdates
polling active simultaneously.
"""
import asyncio

from app.bot.router import TelegramUpdateRouter
from app.bot.telegram_client import get_telegram_client
from app.database import init_db, session_scope
from app.utils.logger import get_logger

logger = get_logger(__name__)


async def main() -> None:
    init_db()
    client = get_telegram_client()
    await client.delete_webhook()  # ensure no webhook is competing with polling
    logger.info("Atlas AI polling started. Press Ctrl+C to stop.")

    offset = None
    while True:
        try:
            result = await client.get_updates(offset=offset, timeout=30)
        except Exception:
            logger.exception("getUpdates failed, retrying in 3s...")
            await asyncio.sleep(3)
            continue

        for update in result.get("result", []):
            offset = update["update_id"] + 1
            with session_scope() as db:
                dispatcher = TelegramUpdateRouter(db)
                try:
                    await dispatcher.dispatch(update)
                except Exception:
                    logger.exception("Error processing update: %s", update)


if __name__ == "__main__":
    asyncio.run(main())
