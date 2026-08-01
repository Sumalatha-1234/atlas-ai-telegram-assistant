"""
News aggregation & deduplication.

Combines results from the NewsProvider and SearchProvider, removes
near-duplicate stories (multiple outlets covering the same event), and
returns a ranked, capped list. This directly implements the "Remove
duplicate information" and "Prioritize important news" requirements.
"""
import difflib
from datetime import datetime, timezone

from app.services.finance.providers.news_provider import NewsAPIProvider
from app.services.finance.providers.search_provider import TavilySearchProvider


def _normalize(title: str) -> str:
    return " ".join(title.lower().split())


def _is_near_duplicate(a: str, b: str, threshold: float = 0.72) -> bool:
    return difflib.SequenceMatcher(None, _normalize(a), _normalize(b)).ratio() >= threshold


def deduplicate(items: list[dict]) -> list[dict]:
    """Greedy O(n^2) dedup — fine at the scale of a few dozen headlines
    per request. Keeps the first (usually most relevant/newest) occurrence."""
    unique: list[dict] = []
    for item in items:
        title = item.get("title") or ""
        if not title:
            continue
        if any(_is_near_duplicate(title, kept.get("title", "")) for kept in unique):
            continue
        unique.append(item)
    return unique


def _recency_score(item: dict) -> float:
    published = item.get("published_at")
    if not published:
        return 0.0
    try:
        dt = datetime.fromisoformat(published.replace("Z", "+00:00"))
        age_hours = (datetime.now(timezone.utc) - dt).total_seconds() / 3600
        return max(0.0, 48 - age_hours)  # more recent = higher score, floor at 48h old
    except ValueError:
        return 0.0


def rank(items: list[dict]) -> list[dict]:
    """Simple, explainable ranking: recency first. This is intentionally
    not ML-based — a transparent heuristic is more trustworthy and
    debuggable for a finance product than a black-box relevance model,
    and the LLM layer does the actual "why it matters" prioritisation."""
    return sorted(items, key=_recency_score, reverse=True)


class NewsAggregator:
    def __init__(self):
        self.news_provider = NewsAPIProvider()
        self.search_provider = TavilySearchProvider()

    async def get_relevant_news(self, query: str, companies: list[str] | None = None, limit: int = 8) -> list[dict]:
        companies = companies or []
        results: list[dict] = []

        results.extend(await self.news_provider.fetch_news(query, limit=limit))
        for symbol in companies[:3]:
            results.extend(await self.news_provider.fetch_news(symbol, limit=4))

        # Search results lack a hard "published_at" so they rank lower by
        # default recency scoring, which is the desired behaviour — they're
        # a supplementary/explanatory source, not breaking news.
        search_results = await self.search_provider.search(query, limit=3)
        results.extend(search_results)

        deduped = deduplicate(results)
        ranked = rank(deduped)
        return ranked[:limit]
