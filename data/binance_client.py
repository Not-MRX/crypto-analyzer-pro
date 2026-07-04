"""
data/binance_client.py
========================
عميل Binance للبيانات اللحظية (Real-Time):
- الشموع اليابانية (Klines / OHLCV) لكل الفريمات الزمنية.
- دفتر الأوامر (Order Book Depth) لتحليل Order Flow.
- السعر اللحظي والتيكر 24 ساعة.
- WebSocket لتحديثات السعر بالملي ثانية دون أي تأخير.

يعمل بدون مفتاح API لكل بيانات السوق العامة (Public Market Data)،
ويستخدم المفتاح فقط إذا أراد المستخدم مستقبلاً بيانات حساب خاص.
"""
from __future__ import annotations

import json
import logging
import threading
from dataclasses import dataclass
from typing import Callable

import pandas as pd

from crypto_analysis_system.config import BINANCE_BASE_URL, CANDLES_LIMIT
from crypto_analysis_system.utils.cache import cached
from crypto_analysis_system.utils.http import APIRequestError, get_json

logger = logging.getLogger("crypto_analysis_system.binance")

OHLCV_COLUMNS = [
    "open_time", "open", "high", "low", "close", "volume",
    "close_time", "quote_volume", "trades", "taker_buy_base",
    "taker_buy_quote", "ignore",
]


class BinanceClient:
    """عميل REST + WebSocket لمنصة Binance (بيانات السوق العامة)."""

    def __init__(self, base_url: str = BINANCE_BASE_URL) -> None:
        self.base_url = base_url

    # ------------------------------------------------------------------
    # الشموع (Klines)
    # ------------------------------------------------------------------
    @cached(ttl=15)
    def get_klines(self, symbol: str, interval: str, limit: int = CANDLES_LIMIT) -> pd.DataFrame:
        """يجلب بيانات الشموع اليابانية OHLCV وتحويلها إلى DataFrame منظّم.

        Args:
            symbol: رمز الزوج مثل "BTCUSDT".
            interval: الفريم الزمني مثل "1h", "4h", "1d", "1w".
            limit: عدد الشموع (حد أقصى 1000 من Binance).
        """
        url = f"{self.base_url}/api/v3/klines"
        params = {"symbol": symbol.upper(), "interval": interval, "limit": limit}
        try:
            raw = get_json(url, params=params)
        except APIRequestError as exc:
            logger.error("فشل جلب الشموع لـ %s/%s: %s", symbol, interval, exc)
            raise

        df = pd.DataFrame(raw, columns=OHLCV_COLUMNS)
        for col in ["open", "high", "low", "close", "volume", "quote_volume",
                    "taker_buy_base", "taker_buy_quote"]:
            df[col] = df[col].astype(float)
        df["open_time"] = pd.to_datetime(df["open_time"], unit="ms")
        df["close_time"] = pd.to_datetime(df["close_time"], unit="ms")
        df["trades"] = df["trades"].astype(int)
        df = df.set_index("open_time")
        return df[["open", "high", "low", "close", "volume", "quote_volume", "trades",
                   "taker_buy_base", "taker_buy_quote", "close_time"]]

    # ------------------------------------------------------------------
    # دفتر الأوامر (Order Book Depth) - أساس Order Flow
    # ------------------------------------------------------------------
    @cached(ttl=3)
    def get_order_book(self, symbol: str, limit: int = 500) -> dict:
        """يجلب دفتر الأوامر (bids/asks) لتحليل اختلال السيولة."""
        url = f"{self.base_url}/api/v3/depth"
        params = {"symbol": symbol.upper(), "limit": limit}
        data = get_json(url, params=params)
        return {
            "bids": [(float(p), float(q)) for p, q in data.get("bids", [])],
            "asks": [(float(p), float(q)) for p, q in data.get("asks", [])],
            "last_update_id": data.get("lastUpdateId"),
        }

    # ------------------------------------------------------------------
    # التيكر اللحظي
    # ------------------------------------------------------------------
    @cached(ttl=3)
    def get_ticker_24h(self, symbol: str) -> dict:
        url = f"{self.base_url}/api/v3/ticker/24hr"
        return get_json(url, params={"symbol": symbol.upper()})

    @cached(ttl=3)
    def get_price(self, symbol: str) -> float:
        url = f"{self.base_url}/api/v3/ticker/price"
        data = get_json(url, params={"symbol": symbol.upper()})
        return float(data["price"])

    @cached(ttl=60)
    def get_exchange_symbols(self, quote_asset: str = "USDT") -> list[str]:
        """يجلب كل الأزواج المتوفرة على Binance مقابل عملة تسعير معينة.

        يُستخدم كتقاطع (intersection) مع قائمة CoinMarketCap لمعرفة
        أي عملات من السوق الكامل متاحة فعليًا للتداول/الرسم البياني هنا.
        """
        url = f"{self.base_url}/api/v3/exchangeInfo"
        data = get_json(url)
        symbols = []
        for s in data.get("symbols", []):
            if s.get("quoteAsset") == quote_asset and s.get("status") == "TRADING":
                symbols.append(s["symbol"])
        return symbols

    # ------------------------------------------------------------------
    # WebSocket للتحديث اللحظي (Real-Time) بالملي ثانية
    # ------------------------------------------------------------------
    def stream_ticker(self, symbol: str, on_message: Callable[[dict], None]) -> "TickerStream":
        """يفتح اتصال WebSocket لتدفق السعر اللحظي لرمز معيّن.

        Returns:
            TickerStream: كائن يحتوي على thread يعمل في الخلفية، يمكن
            إيقافه بواسطة `.stop()`.
        """
        stream = TickerStream(symbol=symbol, on_message=on_message)
        stream.start()
        return stream


@dataclass
class TickerStream:
    """اتصال WebSocket خفيف لتيار سعر لحظي واحد."""

    symbol: str
    on_message: Callable[[dict], None]
    _thread: threading.Thread | None = None
    _stop_event: threading.Event = None  # type: ignore[assignment]
    _ws: object = None

    def __post_init__(self) -> None:
        self._stop_event = threading.Event()

    def _run(self) -> None:
        try:
            import websocket  # websocket-client
        except ImportError:
            logger.error("مكتبة websocket-client غير مثبتة؛ لا يمكن فتح تدفق WebSocket.")
            return

        url = f"wss://stream.binance.com:9443/ws/{self.symbol.lower()}@ticker"

        def _on_message(_ws, message: str) -> None:
            try:
                data = json.loads(message)
                self.on_message(data)
            except Exception:
                logger.exception("خطأ في معالجة رسالة WebSocket")

        def _on_error(_ws, error) -> None:
            logger.warning("خطأ WebSocket لـ %s: %s", self.symbol, error)

        self._ws = websocket.WebSocketApp(url, on_message=_on_message, on_error=_on_error)
        self._ws.run_forever()

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if self._ws is not None:
            try:
                self._ws.close()
            except Exception:
                pass
        self._stop_event.set()


binance_client = BinanceClient()
