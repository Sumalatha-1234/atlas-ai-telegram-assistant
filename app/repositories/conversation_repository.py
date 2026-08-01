"""Data-access layer for Conversation / Message."""
from sqlalchemy.orm import Session

from app.models import Conversation, Message


class ConversationRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_active_conversation(self, user_id: int) -> Conversation | None:
        return (
            self.db.query(Conversation)
            .filter(Conversation.user_id == user_id, Conversation.is_active == True)  # noqa: E712
            .order_by(Conversation.last_message_at.desc())
            .first()
        )

    def start_new_conversation(self, user_id: int, title: str = "New conversation") -> Conversation:
        # Deactivate any previous conversation so there's only ever one
        # "active" thread per user at a time.
        self.db.query(Conversation).filter(
            Conversation.user_id == user_id, Conversation.is_active == True  # noqa: E712
        ).update({"is_active": False})

        conv = Conversation(user_id=user_id, title=title, is_active=True)
        self.db.add(conv)
        self.db.commit()
        self.db.refresh(conv)
        return conv

    def get_or_create_active(self, user_id: int) -> Conversation:
        conv = self.get_active_conversation(user_id)
        return conv or self.start_new_conversation(user_id)

    def add_message(self, conversation_id: int, role: str, content: str, meta_json: str | None = None) -> Message:
        msg = Message(conversation_id=conversation_id, role=role, content=content, meta_json=meta_json)
        self.db.add(msg)

        from datetime import datetime, timezone
        conv = self.db.get(Conversation, conversation_id)
        conv.last_message_at = datetime.now(timezone.utc)

        self.db.commit()
        self.db.refresh(msg)
        return msg

    def get_recent_messages(self, conversation_id: int, limit: int = 20) -> list[Message]:
        msgs = (
            self.db.query(Message)
            .filter(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.desc())
            .limit(limit)
            .all()
        )
        return list(reversed(msgs))
