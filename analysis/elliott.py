"""
analysis/elliott.py
======================
تحليل موجات إليوت (Elliott Wave Theory):

يعتمد على تحديد نقاط التأرجح الكبرى (Major Swing Points) عبر خوارزمية
ZigZag، ثم تصنيف آخر 5-9 نقاط إلى بنية دافعة (Impulse: موجات 1-2-3-4-5)
أو تصحيحية (Corrective: A-B-C)، مع فحص القواعد الرياضية الأساسية
لنظرية إليوت:

القواعد الصارمة للموجة الدافعة (Impulse):
1. الموجة 2 لا تتجاوز بداية الموجة 1 (لا تنعكس أكثر من 100%).
2. الموجة 3 ليست أقصر موجة بين 1، 3، 5.
3. الموجة 4 لا تدخل منطقة سعر الموجة 1 (Overlap) - في الأصول القياسية.

هذا موديول تحليلي احترافي وليس تنبؤيًا حتميًا - نتائجه هي "أفضل
تفسير محتمل" مصحوب بمستوى ثقة، لأن العدّ الموجي طبيعته احتمالية.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

import numpy as np
import pandas as pd


class WaveLabel(str, Enum):
    W1 = "1"
    W2 = "2"
    W3 = "3"
    W4 = "4"
    W5 = "5"
    A = "A"
    B = "B"
    C = "C"


@dataclass
class WavePoint:
    index: pd.Timestamp
    price: float
    label: WaveLabel


@dataclass
class ElliottWaveResult:
    zigzag_points: list[tuple[pd.Timestamp, float]] = field(default_factory=list)
    wave_count: list[WavePoint] = field(default_factory=list)
    pattern_type: str = "unclear"  # "impulse" | "corrective" | "unclear"
    is_valid_impulse: bool = False
    confidence: float = 0.0  # 0.0 - 1.0
    next_expected: str = ""

    def summary(self) -> str:
        if self.pattern_type == "unclear" or not self.wave_count:
            return "تحليل إليوت: لم يتم التعرّف على عدّ موجي واضح بعد."
        labels = "-".join(p.label.value for p in self.wave_count)
        return (
            f"تحليل إليوت: نمط {self.pattern_type} محتمل ({labels}) "
            f"بثقة {self.confidence:.0%}. التوقع القادم: {self.next_expected}"
        )


def _zigzag(df: pd.DataFrame, deviation_pct: float = 3.0) -> list[tuple[pd.Timestamp, float]]:
    """خوارزمية ZigZag: تحدد نقاط التأرجح الكبرى فقط (تتجاهل التذبذب
    الصغير)، وهي الأساس الذي يُبنى عليه عدّ موجات إليوت.

    Args:
        deviation_pct: الحد الأدنى لنسبة الانعكاس (%) لتسجيل نقطة تأرجح جديدة.
    """
    highs, lows, closes = df["high"].values, df["low"].values, df["close"].values
    n = len(df)
    if n < 5:
        return []

    points: list[tuple[int, float, str]] = []
    last_pivot_price = closes[0]
    last_pivot_idx = 0
    direction = None  # "up" or "down"

    for i in range(1, n):
        change_up = (highs[i] - last_pivot_price) / last_pivot_price * 100
        change_down = (last_pivot_price - lows[i]) / last_pivot_price * 100

        if direction in (None, "down") and change_up >= deviation_pct:
            points.append((last_pivot_idx, last_pivot_price, "low" if direction == "down" else "start"))
            last_pivot_price = highs[i]
            last_pivot_idx = i
            direction = "up"
        elif direction in (None, "up") and change_down >= deviation_pct:
            points.append((last_pivot_idx, last_pivot_price, "high" if direction == "up" else "start"))
            last_pivot_price = lows[i]
            last_pivot_idx = i
            direction = "down"
        else:
            # تحديث النقطة المرجعية إذا استمر السعر بالتحرك في نفس الاتجاه
            if direction == "up" and highs[i] > last_pivot_price:
                last_pivot_price = highs[i]
                last_pivot_idx = i
            elif direction == "down" and lows[i] < last_pivot_price:
                last_pivot_price = lows[i]
                last_pivot_idx = i

    points.append((last_pivot_idx, last_pivot_price, "end"))
    return [(df.index[idx], price) for idx, price, _ in points]


def _validate_impulse(prices: list[float]) -> tuple[bool, float]:
    """يفحص القواعد الصارمة الثلاثة لنظرية إليوت على 6 نقاط (0-1-2-3-4-5).

    Returns:
        (is_valid, confidence)
    """
    if len(prices) != 6:
        return False, 0.0
    p0, p1, p2, p3, p4, p5 = prices
    wave1 = abs(p1 - p0)
    wave2 = abs(p2 - p1)
    wave3 = abs(p3 - p2)
    wave4 = abs(p4 - p3)
    wave5 = abs(p5 - p4)
    is_bullish = p1 > p0

    rules_passed = 0
    total_rules = 3

    # القاعدة 1: الموجة 2 لا تنعكس أكثر من 100% من الموجة 1
    if is_bullish:
        rule1 = p2 > p0
    else:
        rule1 = p2 < p0
    rules_passed += int(rule1)

    # القاعدة 2: الموجة 3 ليست أقصر موجة بين 1، 3، 5
    rule2 = wave3 >= min(wave1, wave5) if wave1 > 0 and wave5 > 0 else wave3 >= wave1
    rules_passed += int(rule2)

    # القاعدة 3: الموجة 4 لا تدخل منطقة الموجة 1 (لا تداخل)
    if is_bullish:
        rule3 = p4 > p1
    else:
        rule3 = p4 < p1
    rules_passed += int(rule3)

    confidence = rules_passed / total_rules
    is_valid = rules_passed == total_rules
    return is_valid, confidence


def analyze_elliott_wave(df: pd.DataFrame, deviation_pct: float = 3.0) -> ElliottWaveResult:
    """يشغّل ZigZag لاستخراج نقاط التأرجح، ثم يحاول تركيب عدّ موجي
    (دافع أو تصحيحي) على آخر النقاط، ويتحقق من قواعد إليوت الصارمة.
    """
    zz = _zigzag(df, deviation_pct=deviation_pct)
    if len(zz) < 6:
        return ElliottWaveResult(zigzag_points=zz, pattern_type="unclear", confidence=0.0,
                                    next_expected="تحتاج بيانات أكثر لتكوين عدّ موجي (نقاط تأرجح غير كافية).")

    last6 = zz[-6:]
    prices = [p for _, p in last6]
    is_valid_impulse, confidence = _validate_impulse(prices)

    is_bullish = prices[1] > prices[0]
    impulse_labels = [WaveLabel.W1, WaveLabel.W2, WaveLabel.W3, WaveLabel.W4, WaveLabel.W5]
    wave_points = [
        WavePoint(index=last6[i + 1][0], price=last6[i + 1][1], label=impulse_labels[i])
        for i in range(5)
    ]

    if is_valid_impulse:
        pattern_type = "impulse"
        if is_bullish:
            next_expected = "انتهاء الموجة الدافعة الصعودية (1-5)؛ يُتوقع تصحيح A-B-C هبوطي بعدها."
        else:
            next_expected = "انتهاء الموجة الدافعة الهبوطية (1-5)؛ يُتوقع تصحيح A-B-C صعودي بعدها."
    else:
        pattern_type = "corrective" if confidence < 0.67 else "impulse"
        next_expected = "العدّ الموجي غير مؤكد بالكامل - يُفضّل انتظار تأكيد إضافي (كسر هيكلي أو حجم)."

    return ElliottWaveResult(
        zigzag_points=zz, wave_count=wave_points, pattern_type=pattern_type,
        is_valid_impulse=is_valid_impulse, confidence=round(confidence, 2), next_expected=next_expected,
    )
