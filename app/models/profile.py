"""
Profiles table — long-term memory about the user.

interests / industries / followed_companies / preferred_verticals are
stored as JSON-encoded text columns (SQLite has no native array type).
Helper properties expose them as Python lists so the rest of the codebase
never touches json.loads/dumps directly.
"""
import json
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True, nullable=False)

    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    interests_json: Mapped[str] = mapped_column(Text, default="[]")
    industries_json: Mapped[str] = mapped_column(Text, default="[]")
    followed_companies_json: Mapped[str] = mapped_column(Text, default="[]")
    preferred_verticals_json: Mapped[str] = mapped_column(Text, default='["finance"]')
    timezone: Mapped[str] = mapped_column(String(64), default="UTC")

    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    user: Mapped["User"] = relationship(back_populates="profile")

    @property
    def interests(self) -> list[str]:
        return json.loads(self.interests_json or "[]")

    @interests.setter
    def interests(self, value: list[str]) -> None:
        self.interests_json = json.dumps(value)

    @property
    def industries(self) -> list[str]:
        return json.loads(self.industries_json or "[]")

    @industries.setter
    def industries(self, value: list[str]) -> None:
        self.industries_json = json.dumps(value)

    @property
    def followed_companies(self) -> list[str]:
        return json.loads(self.followed_companies_json or "[]")

    @followed_companies.setter
    def followed_companies(self, value: list[str]) -> None:
        self.followed_companies_json = json.dumps(value)

    @property
    def preferred_verticals(self) -> list[str]:
        return json.loads(self.preferred_verticals_json or '["finance"]')

    @preferred_verticals.setter
    def preferred_verticals(self, value: list[str]) -> None:
        self.preferred_verticals_json = json.dumps(value)
