"""
utils/cache.py
===============
تخزين مؤقت (Cache) خفيف بذاكرة التطبيق لتقليل عدد نداءات الـ API
الخارجية (Binance/CoinGecko/CoinMarketCap) واحترام حدود Rate Limit.

نستخدم TTLCache من مكتبة cachetools، ومزخرف (decorator) بسيط
يمكن استخدامه فوق أي دالة تجلب بيانات.
"""
from __future__ import annotations

import functools
import hashlib
import json
from typing import Any, Callable

from cachetools import TTLCache

from crypto_analysis_system.config import CACHE_TTL_SECONDS

# كاش عام لكل بيانات السوق (حتى 2000 مفتاح مختلف: عملة+فريم+مصدر...)
_GLOBAL_CACHE: TTLCache = TTLCache(maxsize=2000, ttl=CACHE_TTL_SECONDS)


def _make_key(func_name: str, args: tuple, kwargs: dict) -> str:
    raw = f"{func_name}:{args}:{sorted(kwargs.items())}"
    return hashlib.sha256(raw.encode()).hexdigest()


def cached(ttl: int | None = None) -> Callable:
    """مزخرف يخزّن نتيجة الدالة لمدة `ttl` ثانية (أو الافتراضي من config)."""

    def decorator(func: Callable) -> Callable:
        local_cache = TTLCache(maxsize=500, ttl=ttl or CACHE_TTL_SECONDS)

        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            key = _make_key(func.__qualname__, args, kwargs)
            if key in local_cache:
                return local_cache[key]
            result = func(*args, **kwargs)
            local_cache[key] = result
            return result

        wrapper.cache_clear = local_cache.clear  # type: ignore[attr-defined]
        return wrapper

    return decorator


def clear_all_caches() -> None:
    _GLOBAL_CACHE.clear()
