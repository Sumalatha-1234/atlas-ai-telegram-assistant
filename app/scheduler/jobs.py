"""
Background scheduler — the "Scheduler layer" from the architecture
requirement, and what actually delivers proactive /morning, /evening and
/weekly briefings (requirement 5) without the user having to ask.

Uses APScheduler's AsyncIOScheduler with a single job that ticks every
minute, checks which BriefingSchedule rows are due right now (comparing
HH:MM in each schedule's own timezone), generates the briefing, and
pushes it via the Telegram client. A minute-granularity poll is simpler
and more robust to restarts than scheduling N individual cron jobs.
"""
from datetime import datetime
from zoneinfo import ZoneInfo

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.database import session_scope
from app.bot.telegram_client import get_telegram_client
from app.models import User
from app.repositories.briefing_repository import BriefingRepository
from app.services.briefing_service import BriefingService
from app.utils.logger import get_logger

logger = get_logger(__name__)

BRIEFING_LABELS = {"morning": "🌅 *Morning Briefing*", "evening": "🌆 *Evening Wrap-up*", "weekly": "📆 *Weekly Review*"}


async def _run_due_briefings() -> None:
    """
    Because each BriefingSchedule row can carry a different IANA timezone,
    "now" has to be computed per-timezone rather than once globally. We
    first collect the distinct timezones actually configured, then for
    each one compute the local HH:MM/day and ask the repository for
    schedules due at that instant.
    """
    from sqlalchemy import text

    client = get_telegram_client()

    for briefing_type in ("morning", "evening", "weekly"):
        with session_scope() as db:
            timezones = {tz for (tz,) in db.execute(text("SELECT DISTINCT timezone FROM briefing_schedules"))}

        for tz_name in timezones:
            try:
                now = datetime.now(ZoneInfo(tz_name))
            except Exception:
                now = datetime.utcnow()
            current_hhmm = now.strftime("%H:%M")
            current_day = now.strftime("%A")

            with session_scope() as db:
                repo = BriefingRepository(db)
                due = [
                    s for s in repo.get_due_schedules(briefing_type, current_hhmm, current_day)
                    if s.timezone == tz_name
                ]
                for schedule in due:
                    user = db.get(User, schedule.user_id)
                    if not user or not user.is_active:
                        continue
                    try:
                        service = BriefingService(db)
                        content = await service.build_briefing(user, briefing_type)
                        header = BRIEFING_LABELS.get(briefing_type, "*Briefing*")
                        await client.send_message(user.telegram_id, f"{header}\n\n{content}")
                        repo.mark_sent(schedule)
                        logger.info("Sent %s briefing to user %s", briefing_type, user.telegram_id)
                    except Exception:
                        logger.exception("Failed to send %s briefing to user %s", briefing_type, user.id)


def create_scheduler() -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler()
    scheduler.add_job(_run_due_briefings, "interval", minutes=1, id="briefing_dispatcher", max_instances=1)
    return scheduler
