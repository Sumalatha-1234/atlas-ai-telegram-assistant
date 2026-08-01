"""
Telegram webhook receiver.

Telegram POSTs each update here. We validate the secret path segment
(Telegram also supports the X-Telegram-Bot-Api-Secret-Token header, which
we check too), then hand off to the bot router. Processing happens in a
BackgroundTask so we can return 200 to Telegram immediately — Telegram
will retry deliveries that don't get a fast response, which can otherwise
cause duplicate message processing under LLM latency.
"""
from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, Request

from app.bot.router import TelegramUpdateRouter
from app.config import get_settings
from app.database import session_scope
from app.utils.logger import get_logger

router = APIRouter(tags=["webhook"])
logger = get_logger(__name__)


async def _process_update(update: dict) -> None:
    with session_scope() as db:
        dispatcher = TelegramUpdateRouter(db)
        try:
            await dispatcher.dispatch(update)
        except Exception:
            logger.exception("Unhandled error while processing Telegram update: %s", update)


@router.post("/webhook/{secret}")
async def telegram_webhook(
    secret: str,
    request: Request,
    background_tasks: BackgroundTasks,
    x_telegram_bot_api_secret_token: str | None = Header(default=None),
):
    settings = get_settings()
    if secret != settings.telegram_webhook_secret:
        raise HTTPException(status_code=404, detail="Not found")
    if x_telegram_bot_api_secret_token and x_telegram_bot_api_secret_token != settings.telegram_webhook_secret:
        raise HTTPException(status_code=403, detail="Invalid secret token")

    update = await request.json()
    background_tasks.add_task(_process_update, update)
    return {"ok": True}
