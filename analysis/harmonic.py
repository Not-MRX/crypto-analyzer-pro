"""
analysis/harmonic.py
=======================
الأنماط التوافقية (Harmonic Patterns): Gartley, Bat, Butterfly, Crab.

كل نمط يُعرّف بـ5 نقاط تأرجح متتالية X-A-B-C-D، ونسب فيبوناتشي محددة
بين كل ساق (leg):
- XAB: نسبة تصحيح B من الساق XA
- ABC: نسبة تصحيح C من الساق AB
- BCD: امتداد D من الساق BC
- XAD: نسبة D الكلية من الساق XA (تحدد منطقة الانعكاس المحتملة PRZ)

الدقة المطلوبة من المستخدم: تطابق نسب فيبوناتشي بسماحية ±0.1%
(HARMONIC_TOLERANCE في config.py)، وهي دقة صارمة جدًا تُستخدم فقط
لتصنيف النمط كـ"مؤكد" (confirmed) - مع دعم تصنيف "تقريبي" (potential)
بسماحية أوسع (5%) شائعة الاستخدام عمليًا في هذه المدرسة.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from crypto_analysis_system.config import HARMONIC_PATTERNS_RATIOS, HARMONIC_TOLERANCE, SWING_LOOKBACK
from crypto_analysis_system.analysis.smc import SwingType, _find_swing_points

# سماحية "تقريبية" أوسع للاستخدام العملي (النماذج التوافقية نادرًا ما
# تتطابق بدقة رياضية 100%، لذا نصنّف قوة التطابق بدرجات).
PRACTICAL_TOLERANCE = 0.05  # 5%


@dataclass
class HarmonicPattern:
    name: str                 # "Gartley" | "Bat" | "Butterfly" | "Crab"
    points: dict[str, tuple[pd.Timestamp, float]]  # X, A, B, C, D
    bias: str                 # "bullish" (نمط XABCD صاعد => نقطة D قاع) أو "bearish"
    match_precision: float    # 0.0 - 1.0 (1.0 = تطابق رياضي دقيق 0.1%)
    is_confirmed: bool        # True إذا كان التطابق ضمن HARMONIC_TOLERANCE (0.1%)
    completion_zone: tuple[float, float] = (0.0, 0.0)  # PRZ حول نقطة D

    def summary(self) -> str:
        direction = "صعودي" if self.bias == "bullish" else "هبوطي"
        status = "مؤكد بدقة 0.1%" if self.is_confirmed else "محتمل (تقريبي)"
        return f"نمط {self.name} {direction} - {status} (دقة التطابق {self.match_precision:.1%})"


@dataclass
class HarmonicAnalysisResult:
    patterns: list[HarmonicPattern] = field(default_factory=list)

    def summary(self) -> str:
        if not self.patterns:
            return "لم يتم الكشف عن أي نمط توافقي واضح في البيانات الحالية."
        best = max(self.patterns, key=lambda p: p.match_precision)
        return f"تم رصد {len(self.patterns)} نمط/أنماط توافقية. الأقوى: {best.summary()}"


def _ratio(a: float, b: float) -> float:
    """نسبة |b|/|a| مع حماية من القسمة على صفر."""
    return abs(b) / abs(a) if a != 0 else 0.0


def _within_tolerance(value: float, target_range: tuple[float, float], tolerance: float) -> tuple[bool, float]:
    """يفحص إن كانت `value` ضمن `target_range` موسّعًا بنسبة `tolerance`.

    Returns:
        (matched, precision) حيث precision = 1.0 عند التطابق التام مع
        وسط المدى المستهدف، وتقل كلما زاد الانحراف.
    """
    low, high = target_range
    low_ext, high_ext = low * (1 - tolerance), high * (1 + tolerance)
    matched = low_ext <= value <= high_ext
    mid_target = (low + high) / 2
    deviation = abs(value - mid_target) / mid_target if mid_target != 0 else 1.0
    precision = max(0.0, 1.0 - deviation)
    return matched, precision


def _check_pattern(
    name: str, ratios: dict[str, tuple[float, float]],
    x: float, a: float, b: float, c: float, d: float,
) -> tuple[bool, bool, float]:
    """يفحص نقاط X-A-B-C-D مقابل نسب نمط توافقي معيّن.

    Returns:
        (is_confirmed_0.1pct, is_potential_5pct, overall_precision)
    """
    xa = a - x
    ab = b - a
    bc = c - b
    cd = d - c
    ad = d - a  # ساق ارتداد D من A (يُستخدم لحساب نسبة XAD المعيارية)

    xab_ratio = _ratio(xa, ab)
    abc_ratio = _ratio(ab, bc)
    bcd_ratio = _ratio(bc, cd)
    # نسبة XAD المعيارية = مقدار ارتداد D من A كنسبة من الساق XA الأصلية
    # (وليس المسافة من D إلى X، والتي تعطي القيمة المكمّلة الخاطئة 1 - النسبة الصحيحة)
    xad_ratio = _ratio(xa, ad)

    checks = [
        _within_tolerance(xab_ratio, ratios["XAB"], HARMONIC_TOLERANCE),
        _within_tolerance(abc_ratio, ratios["ABC"], HARMONIC_TOLERANCE),
        _within_tolerance(bcd_ratio, ratios["BCD"], HARMONIC_TOLERANCE),
        _within_tolerance(xad_ratio, ratios["XAD"], HARMONIC_TOLERANCE),
    ]
    confirmed = all(c[0] for c in checks)
    precisions_strict = [c[1] for c in checks]

    checks_practical = [
        _within_tolerance(xab_ratio, ratios["XAB"], PRACTICAL_TOLERANCE),
        _within_tolerance(abc_ratio, ratios["ABC"], PRACTICAL_TOLERANCE),
        _within_tolerance(bcd_ratio, ratios["BCD"], PRACTICAL_TOLERANCE),
        _within_tolerance(xad_ratio, ratios["XAD"], PRACTICAL_TOLERANCE),
    ]
    potential = all(c[0] for c in checks_practical)
    overall_precision = sum(precisions_strict) / len(precisions_strict)

    return confirmed, potential, overall_precision


def analyze_harmonic_patterns(df: pd.DataFrame, swing_lookback: int = SWING_LOOKBACK) -> HarmonicAnalysisResult:
    """يبحث في نقاط التأرجح الأخيرة عن تشكيلات X-A-B-C-D تطابق أحد
    الأنماط التوافقية المعروفة (Gartley, Bat, Butterfly, Crab).
    """
    swings = _find_swing_points(df, lookback=swing_lookback)
    if len(swings) < 5:
        return HarmonicAnalysisResult(patterns=[])

    detected: list[HarmonicPattern] = []
    # نأخذ نوافذ متتالية من 5 نقاط تأرجح متعاقبة (X, A, B, C, D)
    # ونشترط تعاقب الاتجاه (قمة/قاع/قمة/قاع/قمة أو العكس) لصلاحية الشكل الهندسي
    for i in range(len(swings) - 5, -1, -1):
        window = swings[i : i + 5]
        kinds = [s.kind for s in window]
        alt1 = [SwingType.HIGH, SwingType.LOW, SwingType.HIGH, SwingType.LOW, SwingType.HIGH]
        alt2 = [SwingType.LOW, SwingType.HIGH, SwingType.LOW, SwingType.HIGH, SwingType.LOW]
        if kinds != alt1 and kinds != alt2:
            continue

        x, a, b, c, d = [s.price for s in window]
        bias = "bullish" if kinds == alt2 else "bearish"  # ينتهي بقاع => نتوقع ارتدادًا صعوديًا

        for pattern_name, ratios in HARMONIC_PATTERNS_RATIOS.items():
            confirmed, potential, precision = _check_pattern(pattern_name, ratios, x, a, b, c, d)
            if confirmed or potential:
                prz_width = abs(d - c) * 0.1
                detected.append(HarmonicPattern(
                    name=pattern_name,
                    points={
                        "X": (window[0].index, x), "A": (window[1].index, a),
                        "B": (window[2].index, b), "C": (window[3].index, c),
                        "D": (window[4].index, d),
                    },
                    bias=bias,
                    match_precision=round(precision, 4),
                    is_confirmed=confirmed,
                    completion_zone=(d - prz_width, d + prz_width),
                ))
        if len(detected) >= 5:  # يكفي أحدث 5 تشكيلات مكتشفة
            break

    detected.sort(key=lambda p: p.match_precision, reverse=True)
    return HarmonicAnalysisResult(patterns=detected)
