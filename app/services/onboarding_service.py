"""
Conversational onboarding — requirement 1.

Implemented as an explicit state machine persisted on `User.onboarding_state`
so it survives process restarts and works naturally over Telegram's
request/response cycle (no in-memory session needed). Each state's handler
returns (reply_text, next_state, keyboard_kind) and the bot layer renders it.
"""
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models import User
from app.repositories.user_repository import UserRepository
from app.repositories.briefing_repository import BriefingRepository

STATE_NOT_STARTED = "NOT_STARTED"
STATE_ASK_NAME = "ASK_NAME"
STATE_ASK_INTERESTS = "ASK_INTERESTS"
STATE_ASK_INDUSTRIES = "ASK_INDUSTRIES"
STATE_ASK_SCHEDULE = "ASK_SCHEDULE"
STATE_ASK_NOTIFICATIONS = "ASK_NOTIFICATIONS"
STATE_DONE = "DONE"

INTEREST_OPTIONS = ["Stocks", "Crypto", "Macro/Economy", "Startups", "Personal Finance", "Real Estate"]
INDUSTRY_OPTIONS = ["Technology", "Finance", "Healthcare", "Energy", "Consumer", "Industrials"]
SCHEDULE_OPTIONS = ["Morning only", "Morning + Evening", "Weekly digest only", "All updates"]


@dataclass
class OnboardingStep:
    text: str
    state: str
    options: list[str] | None = None
    allow_skip: bool = True


class OnboardingService:
    def __init__(self, db: Session):
        self.db = db
        self.user_repo = UserRepository(db)
        self.briefing_repo = BriefingRepository(db)

    def start(self, user: User) -> OnboardingStep:
        self.user_repo.set_onboarding_state(user, STATE_ASK_NAME)
        return OnboardingStep(
            text=(
                "👋 *Welcome to Atlas AI* — think of me as a colleague who tracks markets "
                "so you don't have to.\n\nI'll ask a few quick questions to personalize your "
                "updates. You can skip any of them.\n\nFirst — what should I call you?"
            ),
            state=STATE_ASK_NAME,
        )

    def next_step(self, user: User, user_text: str | None, skipped: bool = False) -> OnboardingStep:
        state = user.onboarding_state
        profile = user.profile
        preference = user.preference

        if state == STATE_ASK_NAME:
            if not skipped and user_text:
                profile.name = user_text.strip()
                self.db.commit()
            self.user_repo.set_onboarding_state(user, STATE_ASK_INTERESTS)
            return OnboardingStep(
                text="Great. What are you interested in? Tap all that apply.",
                state=STATE_ASK_INTERESTS,
                options=INTEREST_OPTIONS,
            )

        if state == STATE_ASK_INTERESTS:
            if not skipped and user_text:
                current = set(profile.interests)
                current.add(user_text)
                profile.interests = list(current)
                self.db.commit()
                return OnboardingStep(
                    text=f"Added *{user_text}*. Tap another, or hit Done.",
                    state=STATE_ASK_INTERESTS,
                    options=INTEREST_OPTIONS + ["✅ Done"],
                )
            self.user_repo.set_onboarding_state(user, STATE_ASK_INDUSTRIES)
            return OnboardingStep(
                text="Which industries do you want to follow?",
                state=STATE_ASK_INDUSTRIES,
                options=INDUSTRY_OPTIONS,
            )

        if state == STATE_ASK_INDUSTRIES:
            if not skipped and user_text:
                current = set(profile.industries)
                current.add(user_text)
                profile.industries = list(current)
                self.db.commit()
                return OnboardingStep(
                    text=f"Added *{user_text}*. Tap another, or hit Done.",
                    state=STATE_ASK_INDUSTRIES,
                    options=INDUSTRY_OPTIONS + ["✅ Done"],
                )
            self.user_repo.set_onboarding_state(user, STATE_ASK_SCHEDULE)
            return OnboardingStep(
                text="How often should I check in with updates?",
                state=STATE_ASK_SCHEDULE,
                options=SCHEDULE_OPTIONS,
            )

        if state == STATE_ASK_SCHEDULE:
            if not skipped and user_text:
                self._apply_schedule_choice(user, user_text)
            self.user_repo.set_onboarding_state(user, STATE_ASK_NOTIFICATIONS)
            return OnboardingStep(
                text="Last thing — want push notifications for breaking/major news, or updates only during briefings?",
                state=STATE_ASK_NOTIFICATIONS,
                options=["🔔 Breaking news + briefings", "🔕 Briefings only"],
            )

        if state == STATE_ASK_NOTIFICATIONS:
            if not skipped and user_text:
                preference.notifications_enabled = "breaking" in user_text.lower() or "🔔" in user_text
                self.db.commit()
            return self.finish(user)

        return self.finish(user)

    def _apply_schedule_choice(self, user: User, choice: str) -> None:
        preference = user.preference
        if "Morning only" in choice:
            preference.morning_briefing_enabled = True
            preference.evening_briefing_enabled = False
            preference.weekly_briefing_enabled = False
        elif "Morning + Evening" in choice:
            preference.morning_briefing_enabled = True
            preference.evening_briefing_enabled = True
            preference.weekly_briefing_enabled = False
        elif "Weekly digest only" in choice:
            preference.morning_briefing_enabled = False
            preference.evening_briefing_enabled = False
            preference.weekly_briefing_enabled = True
        elif "All updates" in choice:
            preference.morning_briefing_enabled = True
            preference.evening_briefing_enabled = True
            preference.weekly_briefing_enabled = True
        self.db.commit()

    def finish(self, user: User) -> OnboardingStep:
        self.user_repo.set_onboarding_state(user, STATE_DONE, completed=True)
        preference = user.preference

        # Materialise BriefingSchedule rows from the preferences chosen above.
        if preference.morning_briefing_enabled:
            self.briefing_repo.upsert_schedule(user.id, "morning", preference.morning_time, tz=user.profile.timezone)
        if preference.evening_briefing_enabled:
            self.briefing_repo.upsert_schedule(user.id, "evening", preference.evening_time, tz=user.profile.timezone)
        if preference.weekly_briefing_enabled:
            self.briefing_repo.upsert_schedule(
                user.id, "weekly", preference.weekly_time, day_of_week=preference.weekly_day, tz=user.profile.timezone
            )

        name = user.profile.name or user.display_name
        return OnboardingStep(
            text=(
                f"✅ All set, {name}! I'll send you briefings based on what you picked — "
                "you can change any of this anytime with /settings.\n\n"
                "Try asking me things like:\n"
                "• _What happened today?_\n"
                "• _Compare Apple and Microsoft_\n"
                "• _Give me a market summary_\n\n"
                "Or run /morning right now for your first briefing."
            ),
            state=STATE_DONE,
        )

    def skip_onboarding(self, user: User) -> OnboardingStep:
        self.user_repo.set_onboarding_state(user, STATE_DONE, completed=True)
        return OnboardingStep(
            text=(
                "No problem — onboarding skipped. I'll use sensible defaults (finance, "
                "general market news, morning briefings). You can personalize anytime "
                "with /settings.\n\nTry /morning to see a sample briefing, or just ask me "
                "something like _\"what happened today?\"_"
            ),
            state=STATE_DONE,
        )
