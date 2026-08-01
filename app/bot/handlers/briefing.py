"""Handlers for /morning, /evening, /weekly and the briefing quick-action buttons."""
from sqlalchemy.orm import Session

from app.bot.telegram_client import TelegramClient
from app.models import User
from app.services.briefing_service import BriefingService

BRIEFING_LABELS = {"morning": "🌅 *Morning Briefing*", "evening": "🌆 *Evening Wrap-up*", "weekly": "📆 *Weekly Review*"}


async def handle_briefing_command(client: TelegramClient, db: Session, user: User, briefing_type: str) -> None:
    await client.send_chat_action(user.telegram_id, "typing")
    service = BriefingService(db)
    content = await service.build_briefing(user, briefing_type)
    header = BRIEFING_LABELS.get(briefing_type, "*Briefing*")
    await client.send_message(user.telegram_id, f"{header}\n\n{content}")
