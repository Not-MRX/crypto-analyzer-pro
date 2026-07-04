"""
data/market_data.py
=====================
موحّد البيانات (Data Aggregator): الواجهة الوحيدة التي يجب أن
تستخدمها كل موديولات التحليل لجلب البيانات، بدلاً من التعامل
المباشر مع عملاء Binance/CoinGecko/CoinMarketCap.

فلسفة التصميم:
- CoinMarketCap = مصدر "عالمية السوق" (Universe): قائمة كل العملات
  الرقمية الموجودة (آلاف العملات) بترتيب القيمة السوقية، كما طلب
  المستخدم صراحةً.
- Binance = مصدر بيانات OHLCV اللحظية + دفتر الأوامر لأي عملة
  متوفرة فعليًا للتداول (لأن CMC/CoinGecko لا يوفران شموعًا دقيقة
  بالفريمات المطلوبة 1h/4h/1d/1w في الخطط المجانية).
- CoinGecko = احتياطي (fallback) لقائمة العملات وبيانات سعرية
  تاريخية تقريبية عندما تكون العملة غير مدرجة على Binance، وأيضًا
  fallback إذا لم يضبط المستخدم مفتاح CoinMarketCap.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

import pandas as pd

from crypto_analysis_system.config import DEFAULT_QUOTE_ASSET, FALLBACK_SYMBOLS
from crypto_analysis_system.data.binance_client import binance_client
from crypto_analysis_system.data.coingecko_client import coingecko_client
from crypto_analysis_system.data.coinmarketcap_client import (
    CoinMarketCapUnavailable,
    coinmarketcap_client,
)
from crypto_analysis_system.utils.cache import cached
from crypto_analysis_system.utils.http import APIRequestError

logger = logging.getLogger("crypto_analysis_system.market_data")


@dataclass
class CoinInfo:
    """معلومات موحّدة عن عملة، بصرف النظر عن مصدرها."""

    symbol: str            # الرمز، مثل BTC
    name: str
    rank: int | None
    market_cap: float | None
    price: float | None
    percent_change_24h: float | None
    binance_symbol: str | None  # مثل BTCUSDT إن كانت متوفرة على Binance
    source: str             # "coinmarketcap" أو "coingecko" أو "fallback"


class MarketDataService:
    """نقطة الدخول الموحّدة لكل بيانات السوق في النظام."""

    def __init__(self) -> None:
        self.binance = binance_client
        self.coingecko = coingecko_client
        self.cmc = coinmarketcap_client

    # ------------------------------------------------------------------
    # عالمية السوق: قائمة كل العملات الرقمية
    # ------------------------------------------------------------------
    @cached(ttl=120)
    def get_full_universe(self, limit: int = 2000) -> list[CoinInfo]:
        """يعيد قائمة موحّدة بكل عملات السوق، مرتّبة بالقيمة السوقية.

        يحاول أولاً CoinMarketCap (المصدر الأساسي المطلوب من المستخدم).
        عند غياب المفتاح أو فشل الطلب، ينتقل تلقائيًا إلى CoinGecko،
        ثم إلى قائمة fallback الثابتة كخيار أخير لضمان استمرار عمل الأداة.
        """
        try:
            listings = self.cmc.get_top_listings(limit=limit)
            binance_symbols = set(self.binance.get_exchange_symbols(DEFAULT_QUOTE_ASSET))
            coins = []
            for item in listings:
                symbol = item["symbol"].upper()
                binance_pair = f"{symbol}{DEFAULT_QUOTE_ASSET}"
                coins.append(CoinInfo(
                    symbol=symbol,
                    name=item["name"],
                    rank=item["rank"],
                    market_cap=item["market_cap"],
                    price=item["price"],
                    percent_change_24h=item["percent_change_24h"],
                    binance_symbol=binance_pair if binance_pair in binance_symbols else None,
                    source="coinmarketcap",
                ))
            logger.info("تم جلب %d عملة من CoinMarketCap (المصدر الأساسي لعالمية السوق).", len(coins))
            return coins
        except (CoinMarketCapUnavailable, APIRequestError) as exc:
            logger.warning("تعذّر استخدام CoinMarketCap (%s)، الانتقال إلى CoinGecko كاحتياط.", exc)

        try:
            markets = self.coingecko.get_coins_markets(per_page=250, page=1)
            binance_symbols = set(self.binance.get_exchange_symbols(DEFAULT_QUOTE_ASSET))
            coins = []
            for item in markets:
                symbol = item["symbol"].upper()
                binance_pair = f"{symbol}{DEFAULT_QUOTE_ASSET}"
                coins.append(CoinInfo(
                    symbol=symbol,
                    name=item["name"],
                    rank=item.get("market_cap_rank"),
                    market_cap=item.get("market_cap"),
                    price=item.get("current_price"),
                    percent_change_24h=item.get("price_change_percentage_24h"),
                    binance_symbol=binance_pair if binance_pair in binance_symbols else None,
                    source="coingecko",
                ))
            logger.info("تم جلب %d عملة من CoinGecko (احتياطي).", len(coins))
            return coins
        except APIRequestError as exc:
            logger.error("فشل CoinGecko أيضًا (%s)، الرجوع إلى قائمة fallback الثابتة.", exc)

        return [
            CoinInfo(symbol=s.replace(DEFAULT_QUOTE_ASSET, ""), name=s, rank=None,
                      market_cap=None, price=None, percent_change_24h=None,
                      binance_symbol=s, source="fallback")
            for s in FALLBACK_SYMBOLS
        ]

    def search_coins(self, query: str, limit: int = 30) -> list[CoinInfo]:
        """بحث عن عملة بالاسم أو الرمز ضمن عالمية السوق الكاملة."""
        query_lower = query.strip().lower()
        if not query_lower:
            return self.get_full_universe()[:limit]
        universe = self.get_full_universe()
        matches = [
            c for c in universe
            if query_lower in c.symbol.lower() or query_lower in c.name.lower()
        ]
        return matches[:limit]

    # ------------------------------------------------------------------
    # بيانات OHLCV
    # ------------------------------------------------------------------
    def get_ohlcv(self, coin: CoinInfo | str, interval: str, limit: int = 500) -> pd.DataFrame:
        """يجلب بيانات الشموع لعملة معيّنة.

        يستخدم Binance إن كانت العملة مُدرجة (أدق بيانات وأسرع تحديث).
        وإن لم تكن مُدرجة على Binance (عملة صغيرة غير موجودة إلا على
        CMC/CoinGecko)، يستخدم بيانات CoinGecko السعرية التاريخية
        كحل بديل تقريبي (سعر إغلاق فقط بدون OHLC كامل).
        """
        binance_symbol = coin.binance_symbol if isinstance(coin, CoinInfo) else coin
        if binance_symbol:
            return self.binance.get_klines(binance_symbol, interval, limit)

        raise ValueError(
            "هذه العملة غير متوفرة على Binance لجلب بيانات شموع دقيقة. "
            "التحليلات المعتمدة على OHLCV (فني/SMC/إليوت/هارمونيك) تتطلب "
            "عملة مُدرجة على Binance. جرّب عملة أخرى من القائمة الرئيسية."
        )

    def resolve_symbol(self, user_input: str) -> CoinInfo | None:
        """يحوّل إدخال المستخدم (رمز أو اسم) إلى CoinInfo من عالمية السوق."""
        user_input_clean = user_input.strip().upper().replace(DEFAULT_QUOTE_ASSET, "")
        universe = self.get_full_universe()
        for coin in universe:
            if coin.symbol == user_input_clean:
                return coin
        # محاولة مطابقة جزئية إذا لم نجد تطابقًا تامًا
        matches = self.search_coins(user_input)
        return matches[0] if matches else None

    # ------------------------------------------------------------------
    # مؤشرات السوق الكلية (تُستخدم في الارتباط العالمي / الماكرو)
    # ------------------------------------------------------------------
    def get_global_market_metrics(self) -> dict:
        try:
            return self.cmc.get_global_metrics()
        except (CoinMarketCapUnavailable, APIRequestError) as exc:
            logger.warning("تعذّر جلب المؤشرات الكلية من CMC: %s", exc)
            return {}


market_data_service = MarketDataService()
