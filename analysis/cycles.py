"""
analysis/cycles.py
=====================
التحليل الزمني والدوري (Cyclical Analysis):

يستخدم تحويل فورييه السريع (FFT) على سلسلة الأسعار (بعد إزالة
الاتجاه العام/detrending) لاستخراج الدورات الزمنية المهيمنة
(Dominant Cycles) - أي كل كم شمعة يتكرر نموذج صعود/هبوط مماثل.

الهدف: الإجابة على سؤال "متى" (timing) بدلاً من "إلى أين" فقط،
عبر تقدير موعد القمة/القاع الدوري القادم بناءً على أطول الدورات
المهيمنة المكتشفة وموقعنا الحالي داخل الدورة.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy.fft import rfft, rfftfreq
from scipy.signal import detrend

from crypto_analysis_system.config import CYCLE_MAX_PERIOD, CYCLE_MIN_PERIOD, CYCLE_TOP_N


@dataclass
class DominantCycle:
    period_bars: float      # طول الدورة بعدد الشموع
    strength: float         # القوة النسبية (0-1) بناءً على سعة الطيف (amplitude)
    bars_since_last_trough: int
    estimated_next_trough_in_bars: int
    estimated_next_peak_in_bars: int


@dataclass
class CycleAnalysisResult:
    dominant_cycles: list[DominantCycle] = field(default_factory=list)
    dominant_period_bars: float | None = None

    def summary(self) -> str:
        if not self.dominant_cycles:
            return "لم يتم رصد دورة زمنية مهيمنة واضحة في البيانات الحالية."
        top = self.dominant_cycles[0]
        return (
            f"الدورة الزمنية المهيمنة ≈ {top.period_bars:.1f} شمعة. "
            f"القاع القادم المتوقع بعد ~{top.estimated_next_trough_in_bars} شمعة، "
            f"والقمة القادمة بعد ~{top.estimated_next_peak_in_bars} شمعة."
        )


def analyze_cycles(
    df: pd.DataFrame,
    min_period: int = CYCLE_MIN_PERIOD,
    max_period: int = CYCLE_MAX_PERIOD,
    top_n: int = CYCLE_TOP_N,
) -> CycleAnalysisResult:
    """يحلل سلسلة الإغلاق باستخدام FFT لاستخراج أهم الدورات الزمنية.

    الخطوات:
    1. إزالة الاتجاه العام (linear detrend) لأن FFT يفترض سلسلة مستقرة.
    2. تطبيق نافذة Hanning لتقليل تسرّب الطيف (spectral leakage).
    3. حساب الطيف الترددي (rfft) وتحويل كل تردد إلى طول دورة بالشموع.
    4. اختيار أقوى `top_n` دورات ضمن المدى [min_period, max_period].
    5. تقدير المسافة الزمنية للقمة/القاع القادم بافتراض دورية منتظمة.
    """
    close = df["close"].values.astype(float)
    n = len(close)
    if n < min_period * 4:
        return CycleAnalysisResult(dominant_cycles=[], dominant_period_bars=None)

    detrended = detrend(close)
    window = np.hanning(n)
    windowed = detrended * window

    spectrum = np.abs(rfft(windowed))
    freqs = rfftfreq(n, d=1.0)  # تردد بوحدة "لكل شمعة"

    # تحويل التردد إلى طول دورة (period = 1/freq)، وتجاهل التردد صفر (المتوسط)
    with np.errstate(divide="ignore"):
        periods = np.where(freqs > 0, 1.0 / np.where(freqs == 0, np.nan, freqs), np.inf)

    valid_mask = (periods >= min_period) & (periods <= max_period)
    valid_periods = periods[valid_mask]
    valid_amplitudes = spectrum[valid_mask]

    if len(valid_periods) == 0:
        return CycleAnalysisResult(dominant_cycles=[], dominant_period_bars=None)

    order = np.argsort(valid_amplitudes)[::-1][:top_n]
    max_amp = valid_amplitudes.max() if valid_amplitudes.max() > 0 else 1.0

    # تحديد آخر قاع محلي في السلسلة الأصلية (لتقدير موقعنا الحالي في الدورة)
    recent_window = min(max_period, n)
    recent_close = close[-recent_window:]
    trough_idx_in_window = int(np.argmin(recent_close))
    bars_since_last_trough = recent_window - 1 - trough_idx_in_window

    cycles: list[DominantCycle] = []
    for idx in order:
        period = float(valid_periods[idx])
        strength = float(valid_amplitudes[idx] / max_amp)
        phase_position = bars_since_last_trough % period
        next_trough_in = period - phase_position
        next_peak_in = (period / 2 - phase_position) % period
        cycles.append(DominantCycle(
            period_bars=round(period, 1),
            strength=round(strength, 3),
            bars_since_last_trough=bars_since_last_trough,
            estimated_next_trough_in_bars=int(round(next_trough_in)),
            estimated_next_peak_in_bars=int(round(next_peak_in)),
        ))

    cycles.sort(key=lambda c: c.strength, reverse=True)
    dominant_period = cycles[0].period_bars if cycles else None
    return CycleAnalysisResult(dominant_cycles=cycles, dominant_period_bars=dominant_period)
