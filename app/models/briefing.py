"""
BriefingSchedules table.

Preference stores the *default* times a user wants briefings, while
BriefingSchedule is the materialised, schedulable record the background
scheduler actually iterates over (one row per briefing type per user).
"""
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class BriefingSchedule(Base):
    __tablename__ = "briefing_schedules"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)

    briefing_type: Mapped[str] = mapped_column(String(16), nullable=False)  # morning | evening | weekly
    scheduled_time: Mapped[str] = mapped_column(String(5), nullable=False)  # HH:MM
    day_of_week: Mapped[str | None] = mapped_column(String(9), nullable=True)  # only for weekly
    timezone: Mapped[str] = mapped_column(String(64), default="UTC")

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    user: Mapped["User"] = relationship(back_populates="briefing_schedules")
