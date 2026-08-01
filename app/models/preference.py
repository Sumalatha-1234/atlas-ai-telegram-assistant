"""
Preferences table — notification & delivery settings, one row per user.
"""
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Preference(Base):
    __tablename__ = "preferences"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True, nullable=False)

    notifications_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    morning_briefing_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    evening_briefing_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    weekly_briefing_enabled: Mapped[bool] = mapped_column(Boolean, default=True)

    morning_time: Mapped[str] = mapped_column(String(5), default="08:00")   # HH:MM, 24h, user's local tz
    evening_time: Mapped[str] = mapped_column(String(5), default="18:00")
    weekly_day: Mapped[str] = mapped_column(String(9), default="Monday")
    weekly_time: Mapped[str] = mapped_column(String(5), default="09:00")

    tone: Mapped[str] = mapped_column(String(32), default="concise")  # concise | detailed | casual

    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    user: Mapped["User"] = relationship(back_populates="preference")
