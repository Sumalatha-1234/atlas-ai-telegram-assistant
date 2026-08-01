"""Handler for free-text messages once onboarding is complete — routes
into the AI conversation engine (requirement 4)."""
from sqlalchemy.orm import Session

from app.bot.telegram_client import TelegramClient
from app.models import User
from app.services.ai.conversation_engine import ConversationEngine


async def handle_chat_message(client: TelegramClient, db: Session, user: User, text: str) -> None:
    await client.send_chat_action(user.telegram_id, "typing")
    engine = ConversationEngine(db)
    reply = await engine.handle_message(user, text)
    await client.send_message(user.telegram_id, reply)
