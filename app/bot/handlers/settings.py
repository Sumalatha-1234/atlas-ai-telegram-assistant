"""Handlers for /settings and its inline-keyboard toggles."""
from sqlalchemy.orm import Session

from app.bot.keyboards import settings_keyboard
from app.bot.telegram_client import TelegramClient
from app.models import User
from app.repositories.briefing_repository import BriefingRepository


async def handle_settings_command(client: TelegramClient, db: Session, user: User) -> None:
    preference = user.preference
    await client.send_message(
        user.telegram_id,
        "⚙️ *Your settings* — tap to toggle:",
        reply_markup=settings_keyboard(preference),
    )


async def handle_settings_toggle(client: TelegramClient, db: Session, user: User, key: str) -> None:
    preference = user.preference
    briefing_repo = BriefingRepository(db)

    field_map = {
        "toggle_morning": "morning_briefing_enabled",
        "toggle_evening": "evening_briefing_enabled",
        "toggle_weekly": "weekly_briefing_enabled",
        "toggle_notifications": "notifications_enabled",
    }
    field = field_map.get(key)
    if not field:
        return

    new_value = not getattr(preference, field)
    setattr(preference, field, new_value)
    db.commit()

    # Keep BriefingSchedule rows in sync with the toggle.
    if field == "morning_briefing_enabled":
        briefing_repo.upsert_schedule(user.id, "morning", preference.morning_time,
                                       tz=user.profile.timezone, is_active=new_value)
    elif field == "evening_briefing_enabled":
        briefing_repo.upsert_schedule(user.id, "evening", preference.evening_time,
                                       tz=user.profile.timezone, is_active=new_value)
    elif field == "weekly_briefing_enabled":
        briefing_repo.upsert_schedule(user.id, "weekly", preference.weekly_time,
                                       day_of_week=preference.weekly_day,
                                       tz=user.profile.timezone, is_active=new_value)

    await client.send_message(
        user.telegram_id, "⚙️ *Your settings* — tap to toggle:", reply_markup=settings_keyboard(preference)
    )
