"""
FastAPI application entrypoint.

Responsibilities:
  * Initialise the database schema on startup.
  * Start the APScheduler background scheduler for briefings.
  * Register the webhook with Telegram if TELEGRAM_WEBHOOK_URL is set.
  * Mount the health and webhook routers.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.bot.telegram_client import get_telegram_client
from app.config import get_settings
from app.database import init_db
from app.routers import health, webhook
from app.scheduler.jobs import create_scheduler
from app.utils.logger import get_logger

logger = get_logger(__name__)
settings = get_settings()
scheduler = create_scheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Atlas AI...")
    init_db()

    if settings.telegram_bot_token:
        client = get_telegram_client()
        if settings.telegram_webhook_url:
            webhook_url = f"{settings.telegram_webhook_url.rstrip('/')}/webhook/{settings.telegram_webhook_secret}"
            try:
                await client.set_webhook(webhook_url, settings.telegram_webhook_secret)
                logger.info("Telegram webhook registered: %s", webhook_url)
            except Exception:
                logger.exception("Failed to register Telegram webhook — check TELEGRAM_WEBHOOK_URL.")
        else:
            logger.warning(
                "TELEGRAM_WEBHOOK_URL is not set — no webhook registered. "
                "Run `python -m scripts.poll` for local development instead."
            )
    else:
        logger.warning("TELEGRAM_BOT_TOKEN is not set — the bot cannot send/receive messages.")

    scheduler.start()
    logger.info("Scheduler started.")

    yield

    scheduler.shutdown(wait=False)
    logger.info("Atlas AI shut down.")


app = FastAPI(
    title="Atlas AI",
    description="An AI-powered Telegram assistant delivering personalized financial intelligence.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(health.router)
app.include_router(webhook.router)


@app.get("/")
async def root():
    return {"service": "Atlas AI", "status": "running"}
