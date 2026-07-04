"""
analysis/onchain.py
======================
التحليل على السلسلة (On-Chain Analysis) - نسخة مصادر مجانية بالكامل
(بناءً على طلب المستخدم صراحةً، بدون Glassnode/Nansen/Whale Alert
المدفوعة).

يجمع هذا الموديول بين مصدرين تقريبيين:
1. Etherscan (Free Tier): تتبع تحويلات ETH الكبيرة من/إلى محافظ
   تبادل معروفة (يتطلب من المستخدم إدخال عناوين محافظ حقيقية في
   `KNOWN_EXCHANGE_WALLETS` بملف data/etherscan_client.py، لأن هذه
   العناوين تتغيّر بمرور الوقت ولا يمكن تضمين قائمة "صحيحة ومضمونة"
   بشكل آلي دون مصدر موثّق لحظيًا).
2. تقريب من بيانات Binance العامة (Taker Buy/Sell Volume): نسبة
   حجم "الشراء بأمر سوقي" إلى الحجم الكلي كمؤشر تقريبي جدًا على ضغط
   التجميع مقابل التصريف - هذا **ليس** بديلاً دقيقًا لتتبع محافظ
   الحيتان الحقيقية، بل مؤشر ثانوي تكميلي يعمل لأي عملة بدون الحاجة
   لعنوان محفظة (متاح بدون قيود مصدر خارجي إضافي).

**تنويه صريح للمستخدم**: التحليل On-Chain الدقيق (كشف تجميع/تصريف
الحيتان الحقيقي) يتطلب عمليًا مزودين متخصصين مدفوعين (Glassnode,
Nansen, Whale Alert). هذا الموديول يقدّم أفضل تقدير ممكن من مصادر
مجانية، ويجب عرضه للمستخدم كمؤشر "منخفض/متوسط الثقة" وليس كحقيقة
مؤكدة.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from crypto_analysis_system.data.etherscan_client import KNOWN_EXCHANGE_WALLETS, etherscan_client


@dataclass
class OnChainSignal:
    source: str
    bias: str        # "accumulation" | "distribution" | "neutral"
    confidence: str   # "low" | "medium" (لا نستخدم "high" أبدًا هنا لأن المصادر مجانية وتقريبية)
    detail: str


@dataclass
class OnChainAnalysisResult:
    signals: list[OnChainSignal] = field(default_factory=list)
    overall_bias: str = "neutral"  # "accumulation" | "distribution" | "neutral"
    data_quality_note: str = (
        "تنويه: هذا التحليل On-Chain يعتمد على مصادر مجانية تقريبية فقط "
        "(Etherscan Free + نسبة الشراء/البيع من Binance). للحصول على دقة "
        "احترافية في تتبع الحيتان الفعلي، يوصى بمزودين متخصصين مدفوعين."
    )

    def summary(self) -> str:
        labels = {"accumulation": "تجميع (Accumulation)", "distribution": "تصريف (Distribution)", "neutral": "محايد"}
        return f"On-Chain: {labels[self.overall_bias]} - {len(self.signals)} إشارة مرصودة."


def _analyze_taker_flow(df: pd.DataFrame, lookback: int = 20) -> OnChainSignal:
    """تقريب تدفق الأموال من بيانات Binance العامة: نسبة taker_buy_base
    إلى الحجم الكلي. نسبة > 55% تقريبًا تشير لضغط شراء بأوامر سوقية
    (buy-side aggression)، وهو مؤشر تكميلي ضعيف على "تجميع" محتمل.
    """
    recent = df.tail(lookback)
    total_volume = recent["volume"].sum()
    taker_buy = recent["taker_buy_base"].sum() if "taker_buy_base" in recent.columns else None

    if taker_buy is None or total_volume == 0:
        return OnChainSignal(
            source="Binance Taker Flow (تقريبي)", bias="neutral", confidence="low",
            detail="بيانات taker buy/sell غير متوفرة لهذه الشموع.",
        )

    buy_ratio = taker_buy / total_volume
    if buy_ratio >= 0.55:
        return OnChainSignal(
            source="Binance Taker Flow (تقريبي)", bias="accumulation", confidence="low",
            detail=f"نسبة الشراء بأمر سوقي {buy_ratio:.0%} من الحجم - ضغط شرائي نسبي.",
        )
    elif buy_ratio <= 0.45:
        return OnChainSignal(
            source="Binance Taker Flow (تقريبي)", bias="distribution", confidence="low",
            detail=f"نسبة الشراء بأمر سوقي {buy_ratio:.0%} فقط من الحجم - ضغط بيعي نسبي.",
        )
    return OnChainSignal(
        source="Binance Taker Flow (تقريبي)", bias="neutral", confidence="low",
        detail=f"نسبة شراء/بيع متوازنة تقريبًا ({buy_ratio:.0%}).",
    )


def _analyze_exchange_wallet_flows(min_eth: float = 100.0) -> list[OnChainSignal]:
    """يفحص تحويلات ETH الكبيرة من/إلى محافظ التبادل المعروفة
    (يتطلب أن يضبط المستخدم عناوين محافظ حقيقية في KNOWN_EXCHANGE_WALLETS).

    - تدفق كبير إلى محفظة تبادل (inflow) => احتمال نية بيع/تصريف قريب.
    - تدفق كبير خارج محفظة تبادل (outflow) => احتمال نقل للتخزين البارد/تجميع.
    """
    signals: list[OnChainSignal] = []
    if not KNOWN_EXCHANGE_WALLETS:
        signals.append(OnChainSignal(
            source="Etherscan Exchange Flows", bias="neutral", confidence="low",
            detail=(
                "لم يتم ضبط عناوين محافظ تبادل في KNOWN_EXCHANGE_WALLETS. "
                "أضف عناوين حقيقية ومحدّثة في data/etherscan_client.py لتفعيل هذا المؤشر."
            ),
        ))
        return signals

    if not etherscan_client.is_configured():
        signals.append(OnChainSignal(
            source="Etherscan Exchange Flows", bias="neutral", confidence="low",
            detail="مفتاح ETHERSCAN_API_KEY غير مضبوط في .env - أضفه لتفعيل تتبع تحويلات الحيتان.",
        ))
        return signals

    inflow_total, outflow_total = 0.0, 0.0
    for label, address in KNOWN_EXCHANGE_WALLETS.items():
        txs = etherscan_client.get_recent_large_eth_transfers(address, min_eth=min_eth)
        for tx in txs:
            if tx["direction"] == "inflow":
                inflow_total += tx["value_eth"]
            else:
                outflow_total += tx["value_eth"]

    if inflow_total == 0 and outflow_total == 0:
        signals.append(OnChainSignal(
            source="Etherscan Exchange Flows", bias="neutral", confidence="low",
            detail="لا توجد تحويلات كبيرة حديثة (> {:.0f} ETH) على المحافظ المرصودة.".format(min_eth),
        ))
    elif inflow_total > outflow_total * 1.3:
        signals.append(OnChainSignal(
            source="Etherscan Exchange Flows", bias="distribution", confidence="medium",
            detail=f"تدفق صافٍ إلى منصات التداول ({inflow_total:.0f} ETH وارد مقابل {outflow_total:.0f} ETH صادر) - احتمال ضغط بيعي.",
        ))
    elif outflow_total > inflow_total * 1.3:
        signals.append(OnChainSignal(
            source="Etherscan Exchange Flows", bias="accumulation", confidence="medium",
            detail=f"تدفق صافٍ خارج منصات التداول ({outflow_total:.0f} ETH صادر مقابل {inflow_total:.0f} ETH وارد) - احتمال تجميع/تخزين.",
        ))
    else:
        signals.append(OnChainSignal(
            source="Etherscan Exchange Flows", bias="neutral", confidence="medium",
            detail="تدفقات الإيداع والسحب من منصات التداول متوازنة تقريبًا.",
        ))
    return signals


def analyze_onchain(df: pd.DataFrame, asset_symbol: str = "") -> OnChainAnalysisResult:
    """يشغّل كل مؤشرات On-Chain المجانية المتاحة ويولّد انحيازًا عامًا.

    Args:
        df: بيانات OHLCV (تُستخدم لتقريب Taker Flow من Binance).
        asset_symbol: رمز العملة (ETH فقط مدعوم حاليًا لتتبع محافظ Etherscan
                      المباشر؛ العملات الأخرى تعتمد فقط على تقريب Taker Flow).
    """
    signals: list[OnChainSignal] = [_analyze_taker_flow(df)]

    if asset_symbol.upper() in ("ETH", "WETH"):
        signals.extend(_analyze_exchange_wallet_flows())

    acc_count = sum(1 for s in signals if s.bias == "accumulation")
    dist_count = sum(1 for s in signals if s.bias == "distribution")
    if acc_count > dist_count:
        overall_bias = "accumulation"
    elif dist_count > acc_count:
        overall_bias = "distribution"
    else:
        overall_bias = "neutral"

    return OnChainAnalysisResult(signals=signals, overall_bias=overall_bias)
