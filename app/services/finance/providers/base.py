"""
Abstract base classes for every external data provider.

The rest of the app depends only on these interfaces, never on a concrete
vendor SDK. Adding a new data source (e.g. swapping NewsAPI for GNews, or
Alpha Vantage for Finnhub) means writing one new class that implements the
relevant interface — no changes anywhere else.
"""
from abc import ABC, abstractmethod


class NewsProviderBase(ABC):
    @abstractmethod
    async def fetch_news(self, query: str, limit: int = 10) -> list[dict]:
        """Return a list of {title, summary, source, url, published_at}."""
        raise NotImplementedError


class MarketDataProviderBase(ABC):
    @abstractmethod
    async def get_quote(self, symbol: str) -> dict | None:
        """Return {symbol, price, change_percent} or None if unavailable."""
        raise NotImplementedError

    @abstractmethod
    async def get_indices(self) -> list[dict]:
        """Return major index snapshots, e.g. S&P 500 / Nasdaq / Dow."""
        raise NotImplementedError


class SearchProviderBase(ABC):
    @abstractmethod
    async def search(self, query: str, limit: int = 5) -> list[dict]:
        """Return a list of {title, summary, url}."""
        raise NotImplementedError
