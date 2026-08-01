"""Data-access layer for BriefingSchedule, used mainly by the scheduler."""
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models import BriefingSchedule


class BriefingRepository:
    def __init__(self, db: Session):
        self.db = db

    def upsert_schedule(self, user_id: int, briefing_type: str, scheduled_time: str,
                         day_of_week: str | None = None, tz: str = "UTC", is_active: bool = True) -> BriefingSchedule:
        existing = (
            self.db.query(BriefingSchedule)
            .filter(BriefingSchedule.user_id == user_id, BriefingSchedule.briefing_type == briefing_type)
            .first()
        )
        if existing:
            existing.scheduled_time = scheduled_time
            existing.day_of_week = day_of_week
            existing.timezone = tz
            existing.is_active = is_active
        else:
            existing = BriefingSchedule(
                user_id=user_id, briefing_type=briefing_type, scheduled_time=scheduled_time,
                day_of_week=day_of_week, timezone=tz, is_active=is_active,
            )
            self.db.add(existing)
        self.db.commit()
        self.db.refresh(existing)
        return existing

    def get_due_schedules(self, briefing_type: str, current_hhmm: str, current_day: str | None = None) -> list[BriefingSchedule]:
        q = self.db.query(BriefingSchedule).filter(
            BriefingSchedule.briefing_type == briefing_type,
            BriefingSchedule.scheduled_time == current_hhmm,
            BriefingSchedule.is_active == True,  # noqa: E712
        )
        if briefing_type == "weekly" and current_day:
            q = q.filter(BriefingSchedule.day_of_week == current_day)
        return q.all()

    def mark_sent(self, schedule: BriefingSchedule) -> None:
        schedule.last_sent_at = datetime.now(timezone.utc)
        self.db.commit()

    def all_active_for_user(self, user_id: int) -> list[BriefingSchedule]:
        return (
            self.db.query(BriefingSchedule)
            .filter(BriefingSchedule.user_id == user_id, BriefingSchedule.is_active == True)  # noqa: E712
            .all()
        )
