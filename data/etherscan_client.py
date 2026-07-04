"""
data/etherscan_client.py
===========================
عميل Etherscan (النسخة المجانية - Free Tier) لتتبع حركات المحافظ
الكبيرة (الحيتان) على شبكة Ethereum وتوكنات ERC-20.

بناءً على طلب المستخدم، نستخدم فقط المصادر المجانية للتحليل
On-Chain (بدون Glassnode/Nansen/Whale Alert المدفوعة). النسخة
المجانية من Etherscan تسمح بـ5 طلبات/ثانية وهو كافٍ لتتبع دوري
لأكبر المحافظ المعروفة (Exchange Wallets) وتدفقات التوكن.

إن لم يُضبط مفتاح ETHERSCAN_API_KEY، يعمل الموديول بحدود أقل جدًا
(يستخدم Etherscan بدون مفتاح - محدود جدًا) أو يُرجع بيانات فارغة
بشكل واضح بدل الفشل الصامت.
"""
from __future__ import annotations

import logging

from crypto_analysis_system.config import API_KEYS
from crypto_analysis_system.utils.cache import cached
from crypto_analysis_system.utils.http import APIRequestError, get_json

logger = logging.getLogger("crypto_analysis_system.etherscan")

ETHERSCAN_BASE_URL = "https://api.etherscan.io/api"

# عناوين محافظ تبادل معروفة (عامة/منشورة) تُستخدم لتقدير تدفقات
# الإيداع/السحب من والى المنصات - وهو مؤشر تقريبي شائع لسلوك "الحيتان".
#
# ملاحظة مهمة: القيم أدناه أمثلة توضيحية فقط بصيغة عنوان صحيحة (placeholder)
# وليست عناوين محافظ فعلية مؤكدة. يجب على المستخدم استبدالها بعناوين محافظ
# التبادل الحقيقية والمحدّثة (تتغيّر بمرور الوقت) من مصدر موثوق مثل
# Etherscan Labels (https://etherscan.io/accounts/label/exchange) قبل
# الاعتماد عليها في تحليل فعلي.
KNOWN_EXCHANGE_WALLETS: dict[str, str] = {
    # "binance_hot_wallet": "0x0000000000000000000000000000000000000000",
}


class EtherscanClient:
    def __init__(self) -> None:
        self.api_key = API_KEYS.etherscan_api_key

    def is_configured(self) -> bool:
        return bool(self.api_key)

    @cached(ttl=60)
    def get_eth_balance(self, address: str) -> float:
        """رصيد ETH لعنوان معيّن (Wei -> ETH)."""
        params = {
            "module": "account", "action": "balance", "address": address,
            "tag": "latest", "apikey": self.api_key or "",
        }
        try:
            data = get_json(ETHERSCAN_BASE_URL, params=params)
            return int(data.get("result", "0")) / 1e18
        except (APIRequestError, ValueError) as exc:
            logger.warning("فشل جلب رصيد ETH لـ %s: %s", address, exc)
            return 0.0

    @cached(ttl=60)
    def get_recent_large_eth_transfers(self, address: str, min_eth: float = 100.0, limit: int = 25) -> list[dict]:
        """آخر تحويلات ETH الكبيرة من/إلى عنوان معيّن (لتقدير نشاط الحيتان)."""
        params = {
            "module": "account", "action": "txlist", "address": address,
            "startblock": 0, "endblock": 99999999, "page": 1, "offset": limit,
            "sort": "desc", "apikey": self.api_key or "",
        }
        try:
            data = get_json(ETHERSCAN_BASE_URL, params=params)
            txs = data.get("result", [])
            if not isinstance(txs, list):
                return []
            large_txs = []
            for tx in txs:
                value_eth = int(tx.get("value", "0")) / 1e18
                if value_eth >= min_eth:
                    large_txs.append({
                        "hash": tx.get("hash"),
                        "from": tx.get("from"),
                        "to": tx.get("to"),
                        "value_eth": value_eth,
                        "timestamp": tx.get("timeStamp"),
                        "direction": "inflow" if tx.get("to", "").lower() == address.lower() else "outflow",
                    })
            return large_txs
        except (APIRequestError, ValueError) as exc:
            logger.warning("فشل جلب التحويلات الكبيرة لـ %s: %s", address, exc)
            return []


etherscan_client = EtherscanClient()
