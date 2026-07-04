"""
data/coingecko_client.py
==========================
عميل CoinGecko: مصدر مساعد/احتياطي لقائمة العملات وبياناتها،
ويُستخدم أيضًا لجلب بيانات لا توفرها CoinMarketCap مجانًا بسهولة
مثل: الروابط لصفحة العملة، الفئات (categories) التفصيلية،
وبيانات تاريخية سريعة (market_chart) لعملات غير مدرجة في Binance.

يعمل بدون مفتاح API (حدود Rate Limit عامة)، ويدعم مفتاح Demo/Pro
اختياري لزيادة الحدود إن توفر.
"""
from __future__ import annotations

import logging

import pandas as pd

from crypto_analysis_system.config import API_KEYS, COINGECKO_BASE_URL
from crypto_analysis_system.utils.cache import cached
from crypto_analysis_system.utils.http import APIRequestError, get_json

logger = logging.getLogger("crypto_analysis_system.coingecko")


class CoinGeckoClient:
    def __init__(self) -> None:
        self.base_url = COINGECKO_BASE_URL
        self.api_key = API_KEYS.coingecko_api_key

    def _headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json"}
        if self.api_key:
            headers["x-cg-demo-api-key"] = self.api_key
        return headers

    @cached(ttl=120)
    def get_coins_markets(self, vs_currency: str = "usd", per_page: int = 250, page: int = 1) -> list[dict]:
        """قائمة عملات مرتّبة بالقيمة السوقية (بديل/تكميل لـ CoinMarketCap)."""
        url = f"{self.base_url}/coins/markets"
        params = {
            "vs_currency": vs_currency,
            "order": "market_cap_desc",
            "per_page": per_page,
            "page": page,
            "sparkline": "false",
            "price_change_percentage": "1h,24h,7d",
        }
        try:
            return get_json(url, params=params, headers=self._headers())
        except APIRequestError as exc:
            logger.error("فشل جلب أسواق CoinGecko: %s", exc)
            raise

    @cached(ttl=300)
    def get_coin_categories(self, coin_id: str) -> list[str]:
        url = f"{self.base_url}/coins/{coin_id}"
        params = {"localization": "false", "tickers": "false", "market_data": "false",
                   "community_data": "false", "developer_data": "false"}
        data = get_json(url, params=params, headers=self._headers())
        return data.get("categories", [])

    @cached(ttl=60)
    def get_market_chart(self, coin_id: str, vs_currency: str = "usd", days: int = 90) -> pd.DataFrame:
        """بيانات سعرية تاريخية (بديل لـ OHLCV عند عدم توفر العملة على Binance)."""
        url = f"{self.base_url}/coins/{coin_id}/market_chart"
        params = {"vs_currency": vs_currency, "days": days}
        data = get_json(url, params=params, headers=self._headers())
        prices = data.get("prices", [])
        df = pd.DataFrame(prices, columns=["timestamp", "close"])
        df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
        df = df.set_index("timestamp")
        return df

    @cached(ttl=600)
    def ping(self) -> bool:
        try:
            get_json(f"{self.base_url}/ping", headers=self._headers())
            return True
        except APIRequestError:
            return False


coingecko_client = CoinGeckoClient()
