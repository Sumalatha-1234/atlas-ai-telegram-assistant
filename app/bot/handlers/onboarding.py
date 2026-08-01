"""Handlers that continue an in-progress onboarding conversation, driven
by either free-text replies or inline-keyboard callback taps."""
from sqlalchemy.orm import Session

from app.bot.keyboards import options_keyboard
from app.bot.telegram_client import TelegramClient
from app.models import User
from app.services.onboarding_service import OnboardingService, STATE_DONE


async def handle_onboarding_text(client: TelegramClient, db: Session, user: User, text: str) -> None:
    onboarding = OnboardingService(db)
    step = onboarding.next_step(user, text)
    markup = options_keyboard(step.options) if step.options else None
    await client.send_message(user.telegram_id, step.text, reply_markup=markup)


async def handle_onboarding_option(client: TelegramClient, db: Session, user: User, option: str) -> None:
    onboarding = OnboardingService(db)
    skipped = option == "✅ Done"
    step = onboarding.next_step(user, None if skipped else option, skipped=skipped)
    markup = options_keyboard(step.options) if step.options else None
    await client.send_message(user.telegram_id, step.text, reply_markup=markup)


async def handle_skip_all(client: TelegramClient, db: Session, user: User) -> None:
    onboarding = OnboardingService(db)
    step = onboarding.skip_onboarding(user)
    await client.send_message(user.telegram_id, step.text)
