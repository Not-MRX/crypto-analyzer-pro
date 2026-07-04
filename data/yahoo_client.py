"""
data/yahoo_client.py
=======================
عميل بيانات Yahoo Finance (عبر مكتبة yfinance) لجلب مؤشرات
الاقتصاد الكلي المستخدمة في تحليل الارتباط العالمي (Intermarket):
- DXY: مؤشر الدولار الأمريكي (رمز ^DXY أو DX-Y.NYB حسب التوفر)
- الذهب: عقود الذهب الآجلة (GC=F) أو صندوق GLD كبديل
- S&P 500: المؤشر (^GSPC)
"""
from __future__ import annotations

import logging

import pandas as pd

from crypto_analysis_system.utils.cache import cached

logger = logging.getLogger("crypto_analysis_system.yahoo")

INTERMARKET_TICKERS = {
    "DXY": "DX-Y.NYB",
    "GOLD": "GC=F",
    "SPX": "^GSPC",
}


class YahooFinanceClient:
    @cached(ttl=300)
    def get_history(self, ticker: str, period: str = "3mo", interval: str = "1d") -> pd.DataFrame:
        """يجلب بيانات تاريخية لمؤشر معيّن. يتطلب مكتبة yfinance مثبتة
        واتصالاً بالإنترنت (تعمل بدون مفتاح API)."""
        try:
            import yfinance as yf
        except ImportError as exc:
            logger.error("مكتبة yfinance غير مثبتة: %s", exc)
            return pd.DataFrame()

        try:
            data = yf.download(ticker, period=period, interval=interval, progress=False, auto_adjust=True)
            if isinstance(data.columns, pd.MultiIndex):
                data.columns = data.columns.get_level_values(0)
            return data
        except Exception as exc:  # yfinance قد يرفع أنواع استثناءات متعددة
            logger.warning("فشل جلب بيانات Yahoo Finance لـ %s: %s", ticker, exc)
            return pd.DataFrame()

    def get_intermarket_snapshot(self, period: str = "3mo") -> dict[str, pd.DataFrame]:
        return {name: self.get_history(ticker, period=period) for name, ticker in INTERMARKET_TICKERS.items()}


yahoo_client = YahooFinanceClient()
