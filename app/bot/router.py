"""
Top-level Telegram update dispatcher.

Receives the raw update dict from the webhook endpoint, figures out
whether it's a text message or a callback-query (inline button tap),
resolves/creates the User row, and routes to the right handler based on
onboarding state and command/text content.
"""
from sqlalchemy.orm import Session

from app.bot.handlers.briefing import handle_briefing_command
from app.bot.handlers.chat import handle_chat_message
from app.bot.handlers.onboarding import handle_onboarding_option, handle_onboarding_text, handle_skip_all
from app.bot.handlers.settings import handle_settings_command, handle_settings_toggle
from app.bot.handlers.start import handle_start
from app.bot.telegram_client import TelegramClient, get_telegram_client
from app.services.user_service import UserService
from app.utils.logger import get_logger

logger = get_logger(__name__)

COMMAND_HANDLERS = {
    "/start": lambda client, db, user, arg: handle_start(client, db, user),
    "/morning": lambda client, db, user, arg: handle_briefing_command(client, db, user, "morning"),
    "/evening": lambda client, db, user, arg: handle_briefing_command(client, db, user, "evening"),
    "/weekly": lambda client, db, user, arg: handle_briefing_command(client, db, user, "weekly"),
    "/settings": lambda client, db, user, arg: handle_settings_command(client, db, user),
    "/help": lambda client, db, user, arg: handle_help(client, db, user),
}


async def handle_help(client: TelegramClient, db: Session, user) -> None:
    await client.send_message(
        user.telegram_id,
        "*Atlas AI — commands*\n\n"
        "/morning — morning market briefing\n"
        "/evening — evening wrap-up\n"
        "/weekly — weekly review\n"
        "/settings — notification & briefing preferences\n\n"
        "Or just ask naturally: _\"what happened today?\"_, "
        "_\"compare Apple and Microsoft\"_, _\"explain this news\"_",
    )


class TelegramUpdateRouter:
    def __init__(self, db: Session):
        self.db = db
        self.client = get_telegram_client()
        self.user_service = UserService(db)

    async def dispatch(self, update: dict) -> None:
        if "message" in update:
            await self._handle_message(update["message"])
        elif "callback_query" in update:
            await self._handle_callback_query(update["callback_query"])
        else:
            logger.info("Ignoring unsupported update type: %s", list(update.keys()))

    async def _resolve_user(self, telegram_user: dict):
        return self.user_service.get_or_create_user(
            telegram_id=telegram_user["id"],
            username=telegram_user.get("username"),
            first_name=telegram_user.get("first_name"),
            last_name=telegram_user.get("last_name"),
        )

    async def _handle_message(self, message: dict) -> None:
        if "text" not in message:
            return  # ignore photos/stickers/etc. for now

        telegram_user = message["from"]
        user = await self._resolve_user(telegram_user)
        text = message["text"].strip()

        if text.startswith("/"):
            command = text.split()[0].split("@")[0]  # strip /cmd@BotName and any args
            arg = text[len(command):].strip()
            handler = COMMAND_HANDLERS.get(command)
            if handler:
                await handler(self.client, self.db, user, arg)
            else:
                await self.client.send_message(user.telegram_id, "Unknown command. Try /help.")
            return

        if not user.onboarding_completed:
            await handle_onboarding_text(self.client, self.db, user, text)
            return

        await handle_chat_message(self.client, self.db, user, text)

    async def _handle_callback_query(self, callback_query: dict) -> None:
        telegram_user = callback_query["from"]
        user = await self._resolve_user(telegram_user)
        data = callback_query.get("data", "")

        await self.client.answer_callback_query(callback_query["id"])

        if data == "onboarding:skip_all":
            await handle_skip_all(self.client, self.db, user)
        elif data.startswith("opt:"):
            option = data[len("opt:"):]
            await handle_onboarding_option(self.client, self.db, user, option)
        elif data.startswith("briefing:"):
            briefing_type = data.split(":", 1)[1]
            await handle_briefing_command(self.client, self.db, user, briefing_type)
        elif data.startswith("settings:"):
            key = data.split(":", 1)[1]
            await handle_settings_toggle(self.client, self.db, user, key)
        else:
            logger.warning("Unhandled callback_data: %s", data)
