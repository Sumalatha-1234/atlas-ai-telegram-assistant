"""
Thin service wrapping UserRepository for use by bot handlers/scheduler —
keeps handlers from importing repositories directly and gives us one place
to add cross-cutting logic (e.g. analytics events) later.
"""
from sqlalchemy.orm import Session

from app.models import User
from app.repositories.user_repository import UserRepository


class UserService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = UserRepository(db)

    def get_or_create_user(self, telegram_id: int, username: str | None,
                            first_name: str | None, last_name: str | None) -> User:
        user = self.repo.get_or_create(telegram_id, username, first_name, last_name)
        self.repo.touch_last_seen(user)
        return user

    def update_profile_field(self, user: User, field: str, value) -> None:
        setattr(user.profile, field, value)
        self.db.commit()

    def update_preference_field(self, user: User, field: str, value) -> None:
        setattr(user.preference, field, value)
        self.db.commit()
