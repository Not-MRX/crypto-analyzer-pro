"""
data/coinmarketcap_client.py
==============================
عميل CoinMarketCap: المصدر الرئيسي لـ"عالمية السوق" في هذا النظام.

بناءً على طلب المستخدم، هذا هو المصدر الأساسي لقائمة كل العملات
الرقمية الموجودة في السوق (آلاف العملات، لا فقط ما هو مُدرج في Binance)،
بما في ذلك: الترتيب بالقيمة السوقية، السعر، نسب التغيّر، الهيمنة،
وبيانات القطاع (Sector/Category) المستخدمة في تحليل الارتباط العالمي.

يتطلب مفتاح API مجاني (Basic Plan) من:
https://coinmarketcap.com/api/
"""
from __future__ import annotations

import logging

from crypto_analysis_system.config import API_KEYS, COINMARKETCAP_BASE_URL
from crypto_analysis_system.utils.cache import cached
from crypto_analysis_system.utils.http import APIRequestError, get_json

logger = logging.getLogger("crypto_analysis_system.coinmarketcap")


class CoinMarketCapUnavailable(Exception):
    """يُرفع عندما يكون مفتاح CMC غير مضبوط أو الطلب فشل."""


class CoinMarketCapClient:
    def __init__(self) -> None:
        self.base_url = COINMARKETCAP_BASE_URL
        self.api_key = API_KEYS.coinmarketcap_api_key

    def _headers(self) -> dict[str, str]:
        if not self.api_key:
            raise CoinMarketCapUnavailable(
                "مفتاح COINMARKETCAP_API_KEY غير مضبوط. أضفه في ملف .env "
                "للحصول على القائمة الكاملة لعملات السوق."
            )
        return {"X-CMC_PRO_API_KEY": self.api_key, "Accept": "application/json"}

    # ------------------------------------------------------------------
    @cached(ttl=120)
    def get_top_listings(self, limit: int = 5000, convert: str = "USD") -> list[dict]:
        """يجلب قائمة كل العملات مرتّبة بالقيمة السوقية (حتى limit عملة).

        هذا هو مصدر "كل عملات السوق" الذي يُبنى عليه اختيار المستخدم
        في الواجهة، بدلاً من الاعتماد فقط على أزواج Binance المدرجة.
        """
        url = f"{self.base_url}/cryptocurrency/listings/latest"
        params = {"start": 1, "limit": min(limit, 5000), "convert": convert, "sort": "market_cap"}
        try:
            data = get_json(url, params=params, headers=self._headers())
        except APIRequestError as exc:
            logger.error("فشل جلب قوائم CoinMarketCap: %s", exc)
            raise

        results = []
        for item in data.get("data", []):
            quote = item.get("quote", {}).get(convert, {})
            results.append({
                "id": item.get("id"),
                "name": item.get("name"),
                "symbol": item.get("symbol"),
                "rank": item.get("cmc_rank"),
                "market_cap": quote.get("market_cap"),
                "price": quote.get("price"),
                "volume_24h": quote.get("volume_24h"),
                "percent_change_1h": quote.get("percent_change_1h"),
                "percent_change_24h": quote.get("percent_change_24h"),
                "percent_change_7d": quote.get("percent_change_7d"),
                "market_cap_dominance": quote.get("market_cap_dominance"),
                "tags": item.get("tags", []),
            })
        return results

    @cached(ttl=300)
    def get_global_metrics(self, convert: str = "USD") -> dict:
        """مؤشرات السوق الكلية: هيمنة BTC/ETH، إجمالي القيمة السوقية،
        إجمالي حجم التداول - تُستخدم في سياق التحليل الماكرو/الارتباط العالمي."""
        url = f"{self.base_url}/global-metrics/quotes/latest"
        data = get_json(url, params={"convert": convert}, headers=self._headers())
        q = data.get("data", {}).get("quote", {}).get(convert, {})
        d = data.get("data", {})
        return {
            "btc_dominance": d.get("btc_dominance"),
            "eth_dominance": d.get("eth_dominance"),
            "total_market_cap": q.get("total_market_cap"),
            "total_volume_24h": q.get("total_volume_24h"),
            "altcoin_market_cap": q.get("altcoin_market_cap") if "altcoin_market_cap" in q else None,
        }

    @cached(ttl=60)
    def search_symbol(self, query: str) -> list[dict]:
        """بحث سريع (client-side) داخل أعلى 5000 عملة بالاسم أو الرمز."""
        query_lower = query.strip().lower()
        listings = self.get_top_listings()
        return [
            c for c in listings
            if query_lower in c["symbol"].lower() or query_lower in c["name"].lower()
        ][:50]

    def is_configured(self) -> bool:
        return bool(self.api_key)


coinmarketcap_client = CoinMarketCapClient()
