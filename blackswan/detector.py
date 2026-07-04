"""
blackswan/detector.py
========================
كاشف البجعة السوداء (Black Swan Detector):

خوارزمية لرصد الشذوذ (Anomaly Detection) في ثلاثة أبعاد متزامنة
قبل/خلال أحداث الانهيار المفاجئ (Flash Crash) أو الارتفاع الجنوني:

1. شذوذ التذبذب (Volatility Z-Score): قفزة حادة في ATR/العائد
   اليومي مقارنة بمتوسطها التاريخي (Z-Score عالٍ).
2. شذوذ الحجم (Volume Spike): حجم تداول يتجاوز المتوسط بعدة أضعاف
   (يشير لتصفية مراكز/ذعر جماعي أو ضخ سيولة غير طبيعي).
3. حركة سعرية متطرفة نسبةً لـATR: شمعة واحدة تتحرك بمقدار كبير جدًا
   من أضعاف ATR الحالي (حركة "غير طبيعية" حتى بمقاييس السوق المتطايرة).

عند تحقق شرطين أو أكثر من الثلاثة معًا، يُصنَّف الوضع كـ"تحذير بجعة
سوداء" لحماية رأس المال (تقليل الرافعة، تشديد وقف الخسارة، أو تجنّب
الدخول الجديد مؤقتًا).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from crypto_analysis_system.analysis.technical import compute_atr
from crypto_analysis_system.config import (
    BLACK_SWAN_PRICE_MOVE_ATR_MULTIPLIER,
    BLACK_SWAN_VOL_ZSCORE_THRESHOLD,
    BLACK_SWAN_VOLUME_SPIKE_MULTIPLIER,
)


@dataclass
class BlackSwanWarning:
    trigger: str
    detail: str
    severity: str  # "moderate" | "high" | "critical"


@dataclass
class BlackSwanResult:
    is_alert: bool
    warnings: list[BlackSwanWarning] = field(default_factory=list)
    volatility_zscore: float = 0.0
    volume_ratio: float = 0.0
    price_move_atr_multiple: float = 0.0

    def summary(self) -> str:
        if not self.is_alert:
            return "كاشف البجعة السوداء: لا توجد إشارات شذوذ حرجة حاليًا."
        triggers = ", ".join(w.trigger for w in self.warnings)
        return f"⚠️ تحذير بجعة سوداء نشط! المحفزات: {triggers}. يُنصح بحماية رأس المال فورًا."


def detect_black_swan(df: pd.DataFrame, lookback: int = 100) -> BlackSwanResult:
    """يفحص آخر شمعة مقابل تاريخ `lookback` شمعة سابقة للكشف عن شذوذ
    متزامن في التذبذب والحجم وحجم الحركة السعرية.
    """
    if len(df) < lookback:
        lookback = max(20, len(df) // 2)

    recent = df.tail(lookback).copy()
    returns = recent["close"].pct_change().dropna()
    atr = compute_atr(recent)

    last_return = returns.iloc[-1] if len(returns) > 0 else 0.0
    return_mean = returns.mean()
    return_std = returns.std()
    volatility_zscore = 0.0 if return_std == 0 or np.isnan(return_std) else (last_return - return_mean) / return_std

    last_volume = recent["volume"].iloc[-1]
    avg_volume = recent["volume"].iloc[:-1].mean()
    volume_ratio = 0.0 if avg_volume == 0 else last_volume / avg_volume

    last_range = recent["high"].iloc[-1] - recent["low"].iloc[-1]
    prev_atr = atr.iloc[-2] if len(atr) > 1 and not np.isnan(atr.iloc[-2]) else atr.iloc[-1]
    price_move_atr_multiple = 0.0 if prev_atr == 0 or np.isnan(prev_atr) else last_range / prev_atr

    warnings: list[BlackSwanWarning] = []

    if abs(volatility_zscore) >= BLACK_SWAN_VOL_ZSCORE_THRESHOLD:
        warnings.append(BlackSwanWarning(
            trigger="Volatility Z-Score",
            detail=f"انحراف تذبذب حاد (Z-Score={volatility_zscore:.2f}) عن المتوسط التاريخي.",
            severity="critical" if abs(volatility_zscore) >= 5 else "high",
        ))

    if volume_ratio >= BLACK_SWAN_VOLUME_SPIKE_MULTIPLIER:
        warnings.append(BlackSwanWarning(
            trigger="Volume Spike",
            detail=f"حجم تداول {volume_ratio:.1f}x أعلى من المتوسط - احتمال تصفية مراكز جماعية.",
            severity="critical" if volume_ratio >= 10 else "high",
        ))

    if price_move_atr_multiple >= BLACK_SWAN_PRICE_MOVE_ATR_MULTIPLIER:
        warnings.append(BlackSwanWarning(
            trigger="Extreme Price Move",
            detail=f"مدى الشمعة الأخيرة {price_move_atr_multiple:.1f}x من ATR الحالي - حركة سعرية شاذة.",
            severity="critical" if price_move_atr_multiple >= 6 else "high",
        ))

    # يُصنَّف كتحذير فعلي إذا تحقق شرطان أو أكثر (لتقليل الإشارات الكاذبة
    # من عامل واحد متطرف بشكل معزول)، أو شرط واحد بشدة "critical"
    is_alert = len(warnings) >= 2 or any(w.severity == "critical" for w in warnings)

    return BlackSwanResult(
        is_alert=is_alert, warnings=warnings,
        volatility_zscore=round(float(volatility_zscore), 2),
        volume_ratio=round(float(volume_ratio), 2),
        price_move_atr_multiple=round(float(price_move_atr_multiple), 2),
    )
