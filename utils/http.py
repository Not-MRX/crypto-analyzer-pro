"""
utils/http.py
=============
غلاف موحّد لطلبات HTTP مع إعادة المحاولة (retry) وتوقيت (timeout)
ومعالجة الأخطاء بشكل متسق عبر كل عملاء البيانات (Binance/CoinGecko/CMC/Yahoo).
"""
from __future__ import annotations

import logging
import time
from typing import Any

import requests

logger = logging.getLogger("crypto_analysis_system.http")

DEFAULT_TIMEOUT = 10
DEFAULT_RETRIES = 3
DEFAULT_BACKOFF = 1.5


class APIRequestError(Exception):
    """يُرفع عند فشل طلب API بعد كل المحاولات."""


def get_json(
    url: str,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: int = DEFAULT_TIMEOUT,
    retries: int = DEFAULT_RETRIES,
) -> Any:
    """يرسل GET ويعيد JSON، مع إعادة محاولة تصاعدية عند الفشل المؤقت."""
    last_exc: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            resp = requests.get(url, params=params, headers=headers, timeout=timeout)
            if resp.status_code == 429:
                wait = DEFAULT_BACKOFF**attempt
                logger.warning("Rate limited by %s, retrying in %.1fs", url, wait)
                time.sleep(wait)
                continue
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException as exc:
            last_exc = exc
            wait = DEFAULT_BACKOFF**attempt
            logger.warning("Request to %s failed (attempt %d/%d): %s", url, attempt, retries, exc)
            time.sleep(wait)
    raise APIRequestError(f"فشل الطلب إلى {url} بعد {retries} محاولات: {last_exc}")
