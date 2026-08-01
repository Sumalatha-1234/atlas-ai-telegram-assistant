"""
Daily/weekly briefing generation — requirement 5.

Pulls market indices + followed-company quotes, aggregates & dedupes
relevant news, and asks the LLM to produce the three-section briefing
(Summary / Why It Matters / Actionable Takeaways) defined in
services/ai/prompts.py.
"""
from sqlalchemy.orm import Session

from app.models import User
from app.services.ai.llm_client import ChatMessage, get_llm_client
from app.services.ai.prompts import briefing_prompt, news_context_block
from app.services.finance.news_aggregator import NewsAggregator
from app.services.finance.providers.market_data_provider import MarketDataProvider


class BriefingService:
    def __init__(self, db: Session):
        self.db = db
        self.llm = get_llm_client()
        self.news_aggregator = NewsAggregator()
        self.market_provider = MarketDataProvider()

    async def build_briefing(self, user: User, briefing_type: str) -> str:
        profile = user.profile
        companies = profile.followed_companies

        indices = await self.market_provider.get_indices()
        company_quotes = await self.market_provider.get_quotes(companies) if companies else []
        market_lines = [f"{q['symbol']}: {q['price']} ({q['change_percent']:+.2f}%)" for q in indices + company_quotes]
        market_block = "\n".join(market_lines) or "No market data available."

        query = " OR ".join(profile.interests or ["stock market"])
        news_items = await self.news_aggregator.get_relevant_news(query=query, companies=companies, limit=8)
        news_block = news_context_block(news_items)

        messages = briefing_prompt(
            briefing_type=briefing_type,
            user_name=profile.name or user.display_name,
            interests=profile.interests,
            followed_companies=companies,
            news_block=news_block,
            market_block=market_block,
        )
        chat_messages = [ChatMessage(role=m["role"], content=m["content"]) for m in messages]
        return await self.llm.complete(chat_messages, max_tokens=700)
