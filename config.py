"""
config.py
=========
الإعدادات المركزية للنظام: مفاتيح API، الفريمات الزمنية المدعومة،
معاملات كل موديول تحليل، وقوائم العملات الافتراضية.

كل القيم القابلة للتعديل من طرف المستخدم موجودة هنا في مكان واحد
لتسهيل الصيانة دون الحاجة للبحث داخل كل موديول.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

# تحميل متغيرات البيئة من ملف .env إن وجد
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _get(name: str, default: str = "") -> str:
    return os.getenv(name, default) or default


@dataclass(frozen=True)
class APIKeys:
    binance_api_key: str = _get("BINANCE_API_KEY")
    binance_api_secret: str = _get("BINANCE_API_SECRET")
    coinmarketcap_api_key: str = _get("COINMARKETCAP_API_KEY")
    coingecko_api_key: str = _get("COINGECKO_API_KEY")
    etherscan_api_key: str = _get("ETHERSCAN_API_KEY")
    whale_alert_api_key: str = _get("WHALE_ALERT_API_KEY")
    openai_api_key: str = _get("OPENAI_API_KEY")
    anthropic_api_key: str = _get("ANTHROPIC_API_KEY")


API_KEYS = APIKeys()

# ---------------------------------------------------------------------------
# الفريمات الزمنية
# ---------------------------------------------------------------------------
TIMEFRAMES: list[str] = ["15m", "1h", "4h", "1d", "1w"]
MTF_TIMEFRAMES: list[str] = ["1h", "4h", "1d", "1w"]  # المستخدمة في التوافق متعدد الفريمات
DEFAULT_TIMEFRAME = "4h"
DEFAULT_QUOTE_ASSET = _get("DEFAULT_QUOTE_ASSET", "USDT")
CANDLES_LIMIT = 500  # عدد الشموع التي تُجلب لكل تحليل

# ---------------------------------------------------------------------------
# قوائم عملات افتراضية (تُستخدم كـ fallback إذا فشل جلب القائمة الكاملة من CMC/CoinGecko)
# ---------------------------------------------------------------------------
FALLBACK_SYMBOLS: list[str] = [
    "BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT",
    "ADAUSDT", "DOGEUSDT", "TRXUSDT", "TONUSDT", "AVAXUSDT",
    "LINKUSDT", "MATICUSDT", "DOTUSDT", "LTCUSDT", "SHIBUSDT",
]

# ---------------------------------------------------------------------------
# معاملات التحليل الفني الكلاسيكي
# ---------------------------------------------------------------------------
RSI_PERIOD = 14
RSI_OVERBOUGHT = 70
RSI_OVERSOLD = 30
MACD_FAST = 12
MACD_SLOW = 26
MACD_SIGNAL = 9
EMA_PERIODS = [20, 50, 100, 200]
BOLLINGER_PERIOD = 20
BOLLINGER_STD = 2
ATR_PERIOD = 14

# ---------------------------------------------------------------------------
# معاملات SMC / Price Action
# ---------------------------------------------------------------------------
SWING_LOOKBACK = 3          # عدد الشموع على كل جانب لتحديد Swing High/Low
FVG_MIN_GAP_PCT = 0.05      # الحد الأدنى لحجم الفجوة كنسبة % لاعتبارها FVG صالحة
ORDER_BLOCK_LOOKBACK = 50   # نطاق البحث عن Order Blocks

# ---------------------------------------------------------------------------
# معاملات الأنماط التوافقية (Harmonic)
# ---------------------------------------------------------------------------
HARMONIC_TOLERANCE = 0.001  # 0.1% دقة نسب فيبوناتشي كما طلب المستخدم
HARMONIC_PATTERNS_RATIOS = {
    "Gartley": {"XAB": (0.618, 0.618), "ABC": (0.382, 0.886), "BCD": (1.13, 1.618), "XAD": (0.786, 0.786)},
    "Bat": {"XAB": (0.382, 0.5), "ABC": (0.382, 0.886), "BCD": (1.618, 2.618), "XAD": (0.886, 0.886)},
    "Butterfly": {"XAB": (0.786, 0.786), "ABC": (0.382, 0.886), "BCD": (1.618, 2.24), "XAD": (1.27, 1.618)},
    "Crab": {"XAB": (0.382, 0.618), "ABC": (0.382, 0.886), "BCD": (2.24, 3.618), "XAD": (1.618, 1.618)},
}

# ---------------------------------------------------------------------------
# معاملات التحليل الزمني/الدوري (Cycles)
# ---------------------------------------------------------------------------
CYCLE_MIN_PERIOD = 5
CYCLE_MAX_PERIOD = 120
CYCLE_TOP_N = 3

# ---------------------------------------------------------------------------
# كاشف البجعة السوداء
# ---------------------------------------------------------------------------
BLACK_SWAN_VOL_ZSCORE_THRESHOLD = 3.0
BLACK_SWAN_VOLUME_SPIKE_MULTIPLIER = 5.0
BLACK_SWAN_PRICE_MOVE_ATR_MULTIPLIER = 4.0

# ---------------------------------------------------------------------------
# إدارة المخاطر
# ---------------------------------------------------------------------------
RISK_ATR_SL_MULTIPLIER = 1.5
RISK_ATR_TP_MULTIPLIERS = [1.5, 3.0, 5.0]  # TP1, TP2, TP3 كأضعاف ATR
RISK_MAX_ACCOUNT_RISK_PCT = 1.0            # % من رأس المال المخاطر به لكل صفقة (افتراضي)

# ---------------------------------------------------------------------------
# مجلس الخبراء
# ---------------------------------------------------------------------------
AGENT_WEIGHTS = {
    "bullish_agent": 1.0,
    "bearish_agent": 1.0,
    "macro_agent": 1.2,       # وزن أعلى قليلاً للماكرو لأنه يمثل السياق الأشمل
    "risk_agent": 0.8,
}

# ---------------------------------------------------------------------------
# التخزين المؤقت (Cache)
# ---------------------------------------------------------------------------
CACHE_TTL_SECONDS = int(_get("CACHE_TTL_SECONDS", "30"))

# ---------------------------------------------------------------------------
# نقاط نهاية الـ API الخارجية
# ---------------------------------------------------------------------------
BINANCE_BASE_URL = "https://api.binance.com"
BINANCE_FUTURES_BASE_URL = "https://fapi.binance.com"
COINGECKO_BASE_URL = "https://api.coingecko.com/api/v3"
COINMARKETCAP_BASE_URL = "https://pro-api.coinmarketcap.com/v1"
