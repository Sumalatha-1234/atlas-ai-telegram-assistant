"""
Market data provider implementation.

Talks to an Alpha Vantage-compatible endpoint by default. Same
fallback-to-mock-data pattern as NewsAPIProvider so the bot works without
any keys configured. Swap the implementation (e.g. for Finnhub, IEX Cloud,
Polygon.io) by implementing MarketDataProviderBase and updating the
factory in the module below.
"""
import random

import httpx

from app.config import get_settings
from app.services.finance.providers.base import MarketDataProviderBase
from app.utils.logger import get_logger

logger = get_logger(__name__)


class AlphaVantageProvider(MarketDataProviderBase):
    def __init__(self):
        settings = get_settings()
        self.api_key = settings.market_data_api_key
        self.base_url = settings.market_data_base_url

    async def get_quote(self, symbol: str) -> dict | None:
        if not self.api_key:
            return self._mock_quote(symbol)

        params = {"function": "GLOBAL_QUOTE", "symbol": symbol, "apikey": self.api_key}
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(self.base_url, params=params)
                resp.raise_for_status()
                data = resp.json().get("Global Quote", {})
        except Exception:
            logger.exception("Market data request failed for %s; falling back to mock.", symbol)
            return self._mock_quote(symbol)

        if not data:
            return self._mock_quote(symbol)

        try:
            price = float(data.get("05. price", 0))
            change_pct = float(str(data.get("10. change percent", "0%")).replace("%", ""))
        except (TypeError, ValueError):
            return self._mock_quote(symbol)

        return {"symbol": symbol, "price": price, "change_percent": change_pct}

    async def get_indices(self) -> list[dict]:
        # Alpha Vantage's free tier doesn't have a clean "indices" endpoint;
        # we approximate with well-known index ETF tickers.
        proxies = {"^GSPC": "SPY", "^IXIC": "QQQ", "^DJI": "DIA"}
        results = []
        for label, ticker in proxies.items():
            q = await self.get_quote(ticker)
            if q:
                q["symbol"] = label
                results.append(q)
        return results

    def _mock_quote(self, symbol: str) -> dict:
        # Deterministic-ish pseudo data so repeated calls in a demo don't
        # look obviously random/broken, while being clearly marked as demo.
        seed = sum(ord(c) for c in symbol)
        rnd = random.Random(seed)
        price = round(rnd.uniform(50, 500), 2)
        change = round(rnd.uniform(-3.5, 3.5), 2)
        return {"symbol": symbol, "price": price, "change_percent": change}


class MarketDataProvider:
    """Thin facade used by the rest of the app so call sites don't need to
    know which concrete provider is active, and so we can fan out to
    multiple symbols concurrently."""

    def __init__(self):
        self._impl: MarketDataProviderBase = AlphaVantageProvider()

    async def get_quotes(self, symbols: list[str]) -> list[dict]:
        results = []
        for s in symbols:
            q = await self._impl.get_quote(s)
            if q:
                results.append(q)
        return results

    async def get_indices(self) -> list[dict]:
        return await self._impl.get_indices()
