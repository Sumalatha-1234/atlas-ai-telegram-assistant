"""
Data-access layer for User / Profile / Preference.

Repositories are the only place in the codebase allowed to write raw
SQLAlchemy queries. Services call these methods rather than touching
`db.query(...)` directly — this keeps persistence concerns isolated and
makes the services layer easy to unit test with a fake repository.
"""
from sqlalchemy.orm import Session

from app.models import User, Profile, Preference


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_telegram_id(self, telegram_id: int) -> User | None:
        return self.db.query(User).filter(User.telegram_id == telegram_id).first()

    def get_by_id(self, user_id: int) -> User | None:
        return self.db.get(User, user_id)

    def create(self, telegram_id: int, username: str | None, first_name: str | None, last_name: str | None) -> User:
        user = User(telegram_id=telegram_id, username=username, first_name=first_name, last_name=last_name)
        self.db.add(user)
        self.db.flush()

        # Every user gets an empty profile + default preferences immediately
        # so downstream code never has to null-check them.
        self.db.add(Profile(user_id=user.id))
        self.db.add(Preference(user_id=user.id))
        self.db.commit()
        self.db.refresh(user)
        return user

    def get_or_create(self, telegram_id: int, username: str | None = None,
                       first_name: str | None = None, last_name: str | None = None) -> User:
        user = self.get_by_telegram_id(telegram_id)
        if user:
            return user
        return self.create(telegram_id, username, first_name, last_name)

    def touch_last_seen(self, user: User) -> None:
        from datetime import datetime, timezone
        user.last_seen_at = datetime.now(timezone.utc)
        self.db.commit()

    def set_onboarding_state(self, user: User, state: str, completed: bool | None = None) -> None:
        user.onboarding_state = state
        if completed is not None:
            user.onboarding_completed = completed
        self.db.commit()

    def all_active(self) -> list[User]:
        return self.db.query(User).filter(User.is_active == True).all()  # noqa: E712

    def get_profile(self, user: User) -> Profile:
        return user.profile

    def get_preference(self, user: User) -> Preference:
        return user.preference

    def save(self) -> None:
        self.db.commit()
