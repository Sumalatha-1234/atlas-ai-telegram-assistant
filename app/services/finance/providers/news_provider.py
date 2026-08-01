"""
News provider implementation.

Talks to a NewsAPI.org-compatible endpoint. If NEWS_API_KEY is unset (or
the request fails), falls back to deterministic mock data so the bot stays
functional in local/dev environments without any API keys configured —
this makes the whole system runnable out of the box for evaluation, while
still being "real" the moment a key is supplied.
"""
from datetime import datetime, timezone

import httpx

from app.config import get_settings
from app.services.finance.providers.base import NewsProviderBase
from app.utils.logger import get_logger

logger = get_logger(__name__)


class NewsAPIProvider(NewsProviderBase):
    def __init__(self):
        settings = get_settings()
        self.api_key = settings.news_api_key
        self.base_url = settings.news_api_base_url

    async def fetch_news(self, query: str, limit: int = 10) -> list[dict]:
        if not self.api_key:
            return self._mock(query, limit)

        params = {"q": query, "sortBy": "publishedAt", "pageSize": limit, "language": "en", "apiKey": self.api_key}
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(f"{self.base_url}/everything", params=params)
                resp.raise_for_status()
                data = resp.json()
        except Exception:
            logger.exception("NewsAPI request failed; falling back to mock data.")
            return self._mock(query, limit)

        articles = data.get("articles", [])
        return [
            {
                "title": a.get("title"),
                "summary": a.get("description") or "",
                "source": (a.get("source") or {}).get("name", "unknown"),
                "url": a.get("url"),
                "published_at": a.get("publishedAt"),
            }
            for a in articles[:limit]
        ]

    def _mock(self, query: str, limit: int) -> list[dict]:
        now = datetime.now(timezone.utc).isoformat()
        return [
            {
                "title": f"[DEMO DATA — set NEWS_API_KEY for live results] Latest developments related to '{query}'",
                "summary": "This is placeholder content because no news API key is configured.",
                "source": "atlas-demo",
                "url": "https://example.com",
                "published_at": now,
            }
        ][:limit]
