"""
Conversation engine — the AI conversation layer described in requirement 4.

Responsible for:
  1. Loading rolling context (recent messages) from the DB.
  2. Deciding whether the user's message needs live finance data
     (lightweight keyword/intent detection — good enough for a bot;
     swap for a proper intent classifier or function-calling if desired).
  3. Building the final prompt (persona + profile + optional live-data
     context + history) and calling the LLM.
  4. Persisting both the user message and the assistant reply.
"""
import re

from sqlalchemy.orm import Session

from app.models import User, Conversation
from app.repositories.conversation_repository import ConversationRepository
from app.services.ai.llm_client import ChatMessage, get_llm_client
from app.services.ai.prompts import conversation_system_prompt, news_context_block
from app.services.finance.news_aggregator import NewsAggregator
from app.services.finance.providers.market_data_provider import MarketDataProvider
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Very deliberately simple: this is a keyword heuristic, not a full intent
# classifier. It's enough to decide "should I fetch live data before
# answering", which is the only branching decision this layer needs to make.
FINANCE_TRIGGER_WORDS = re.compile(
    r"\b(stock|shares?|market|earnings|price|quote|nasdaq|dow|s&p|inflation|"
    r"fed|rate|economy|economic|compare|news|today|yesterday|happened|update)\b",
    re.IGNORECASE,
)

TICKER_LIKE = re.compile(r"\b[A-Z]{1,5}\b")

# A short list of common name -> ticker mappings so "compare apple and
# microsoft" resolves without the user needing to know ticker symbols.
COMPANY_ALIASES = {
    "apple": "AAPL", "microsoft": "MSFT", "google": "GOOGL", "alphabet": "GOOGL",
    "amazon": "AMZN", "meta": "META", "facebook": "META", "tesla": "TSLA",
    "nvidia": "NVDA", "netflix": "NFLX", "berkshire": "BRK.B",
}


class ConversationEngine:
    def __init__(self, db: Session):
        self.db = db
        self.conv_repo = ConversationRepository(db)
        self.llm = get_llm_client()
        self.news_aggregator = NewsAggregator()
        self.market_provider = MarketDataProvider()

    def _extract_companies(self, text: str) -> list[str]:
        found = set()
        lower = text.lower()
        for name, ticker in COMPANY_ALIASES.items():
            if name in lower:
                found.add(ticker)
        return list(found)

    async def _gather_live_context(self, user_text: str, followed_companies: list[str]) -> str:
        """Only hit external providers when the message plausibly needs
        fresh data — keeps latency and API cost down for casual chit-chat."""
        if not FINANCE_TRIGGER_WORDS.search(user_text):
            return ""

        companies = self._extract_companies(user_text) or followed_companies[:5]
        news_items: list[dict] = []
        try:
            news_items = await self.news_aggregator.get_relevant_news(
                query=user_text, companies=companies, limit=6
            )
        except Exception:
            logger.exception("News aggregation failed; continuing without it.")

        quotes_block = ""
        if companies:
            try:
                quotes = await self.market_provider.get_quotes(companies)
                if quotes:
                    quotes_block = "\n".join(
                        f"{q['symbol']}: {q['price']} ({q['change_percent']:+.2f}%)" for q in quotes
                    )
            except Exception:
                logger.exception("Market data fetch failed; continuing without it.")

        block = news_context_block(news_items)
        if quotes_block:
            block += f"\n\nLive quotes:\n{quotes_block}"
        return block

    async def handle_message(self, user: User, user_text: str) -> str:
        conversation: Conversation = self.conv_repo.get_or_create_active(user.id)
        profile = user.profile
        preference = user.preference

        live_context = await self._gather_live_context(user_text, profile.followed_companies)

        system_prompt = conversation_system_prompt(
            user_name=profile.name or user.display_name,
            interests=profile.interests,
            industries=profile.industries,
            followed_companies=profile.followed_companies,
            tone=preference.tone if preference else "concise",
        )

        history = self.conv_repo.get_recent_messages(conversation.id, limit=12)

        messages = [ChatMessage(role="system", content=system_prompt)]
        if live_context:
            messages.append(ChatMessage(role="system", content=live_context))
        for m in history:
            if m.role in ("user", "assistant"):
                messages.append(ChatMessage(role=m.role, content=m.content))
        messages.append(ChatMessage(role="user", content=user_text))

        self.conv_repo.add_message(conversation.id, "user", user_text)
        reply = await self.llm.complete(messages)
        self.conv_repo.add_message(conversation.id, "assistant", reply)

        return reply
