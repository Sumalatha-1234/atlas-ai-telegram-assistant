"""Handlers for /start and the general onboarding flow entry point."""
from app.bot.keyboards import skip_keyboard
from app.bot.telegram_client import TelegramClient
from app.models import User
from app.services.onboarding_service import OnboardingService, STATE_DONE
from sqlalchemy.orm import Session


async def handle_start(client: TelegramClient, db: Session, user: User) -> None:
    if user.onboarding_completed:
        await client.send_message(
            user.telegram_id,
            f"Welcome back, {user.profile.name or user.display_name}. "
            "Try /morning for today's briefing, or just ask me a question.",
        )
        return

    onboarding = OnboardingService(db)
    step = onboarding.start(user)
    await client.send_message(user.telegram_id, step.text, reply_markup=skip_keyboard())
