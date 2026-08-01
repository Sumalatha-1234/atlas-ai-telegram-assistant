"""
Turns raw (deduplicated, ranked) news + market data into the finished,
LLM-generated narrative used both in ad-hoc chat answers and in
scheduled briefings. This is where "why it matters" and "actionable
insight" generation happens per requirement 3.
"""
from app.services.ai.llm_client import ChatMessage, get_llm_client
from app.services.ai.prompts import insight_prompt


class InsightGenerator:
    def __init__(self):
        self.llm = get_llm_client()

    async def generate(self, topic: str, items: list[dict]) -> str:
        messages = insight_prompt(topic, items)
        chat_messages = [ChatMessage(role=m["role"], content=m["content"]) for m in messages]
        return await self.llm.complete(chat_messages)
