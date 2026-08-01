"""
Import every model here so that `Base.metadata.create_all()` in
app/database.py sees the full schema regardless of which module
triggered the import.
"""
from app.models.user import User
from app.models.profile import Profile
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.preference import Preference
from app.models.briefing import BriefingSchedule

__all__ = [
    "User",
    "Profile",
    "Conversation",
    "Message",
    "Preference",
    "BriefingSchedule",
]
