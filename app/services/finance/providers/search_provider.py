"""
Generic web search provider (used for ad-hoc "explain this" / research
style queries the news provider isn't a great fit for). Defaults to a
Tavily-compatible API; falls back to mock data without a key.
"""
import httpx

from app.config import get_settings
from app.services.finance.providers.base import SearchProviderBase
from app.utils.logger import get_logger

logger = get_logger(__name__)


class TavilySearchProvider(SearchProviderBase):
    def __init__(self):
        settings = get_settings()
        self.api_key = settings.search_api_key
        self.base_url = settings.search_api_base_url

    async def search(self, query: str, limit: int = 5) -> list[dict]:
        if not self.api_key:
            return self._mock(query, limit)

        payload = {"api_key": self.api_key, "query": query, "max_results": limit}
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(f"{self.base_url}/search", json=payload)
                resp.raise_for_status()
                data = resp.json()
        except Exception:
            logger.exception("Search API request failed; falling back to mock data.")
            return self._mock(query, limit)

        return [
            {"title": r.get("title"), "summary": r.get("content", ""), "url": r.get("url")}
            for r in data.get("results", [])[:limit]
        ]

    def _mock(self, query: str, limit: int) -> list[dict]:
        return [
            {
                "title": f"[DEMO DATA — set SEARCH_API_KEY for live results] Search result for '{query}'",
                "summary": "This is placeholder content because no search API key is configured.",
                "url": "https://example.com",
            }
        ][:limit]
