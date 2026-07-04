"""
mtf/confluence.py
====================
التوافق متعدد الفريمات (Multi-Timeframe Confluence):

يشغّل التحليل الفني الكلاسيكي (كأسرع وأخف موديول) على كل فريم من
MTF_TIMEFRAMES (1h, 4h, 1d, 1w)، ويقيس درجة توافق الانحياز
(bullish/bearish) بينها. الهدف تقليل الإشارات الكاذبة الناتجة عن
الاعتماد على فريم واحد فقط.

منطق الترجيح: الفريمات الأعلى (1w, 1d) تُعطى وزنًا أكبر من الفريمات
الأدنى (1h, 4h) لأنها تعكس اتجاهًا أكثر استقرارًا وأقل ضجيجًا،
باتباع مبدأ "الفريم الأعلى يحدد الاتجاه، الفريم الأدنى يحدد التوقيت".
"""
from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from crypto_analysis_system.analysis.technical import analyze_technical
from crypto_analysis_system.config import MTF_TIMEFRAMES

# وزن كل فريم زمني في حساب التوافق الكلي (الفريمات الأعلى أثقل)
TIMEFRAME_WEIGHTS: dict[str, float] = {"1h": 0.8, "4h": 1.0, "1d": 1.3, "1w": 1.5}


@dataclass
class TimeframeBias:
    timeframe: str
    bias: str      # "bullish" | "bearish" | "neutral"
    score: float    # -1.0 .. +1.0


@dataclass
class MTFConfluenceResult:
    timeframe_biases: list[TimeframeBias] = field(default_factory=list)
    confluence_score: float = 0.0    # -1.0 .. +1.0 (مرجّح بالوزن)
    confluence_pct: float = 0.0       # نسبة الفريمات المتوافقة مع الانحياز الغالب (0-100%)
    overall_bias: str = "neutral"
    is_strong_confluence: bool = False  # True إذا اتفقت كل الفريمات على نفس الاتجاه

    def summary(self) -> str:
        labels = {"bullish": "صعودي", "bearish": "هبوطي", "neutral": "محايد"}
        strength = "قوي جدًا (اتفاق كامل)" if self.is_strong_confluence else f"{self.confluence_pct:.0f}% توافق"
        return f"MTF Confluence: انحياز {labels[self.overall_bias]} - {strength}."


def analyze_mtf_confluence(
    ohlcv_by_timeframe: dict[str, pd.DataFrame], timeframes: list[str] = MTF_TIMEFRAMES,
) -> MTFConfluenceResult:
    """يحسب التوافق متعدد الفريمات بناءً على بيانات OHLCV مجهّزة مسبقًا
    لكل فريم (لتجنّب استدعاء الشبكة داخل هذا الموديول - فصل الاهتمامات).

    Args:
        ohlcv_by_timeframe: dict يربط كل فريم زمني بـ DataFrame OHLCV خاص به.
        timeframes: قائمة الفريمات المطلوب تضمينها (افتراضيًا من config).
    """
    biases: list[TimeframeBias] = []
    for tf in timeframes:
        df = ohlcv_by_timeframe.get(tf)
        if df is None or df.empty:
            continue
        try:
            result = analyze_technical(df)
        except ValueError:
            continue
        biases.append(TimeframeBias(timeframe=tf, bias=result.overall_bias, score=result.overall_score))

    if not biases:
        return MTFConfluenceResult(timeframe_biases=[], confluence_score=0.0, confluence_pct=0.0, overall_bias="neutral")

    weighted_sum = sum(b.score * TIMEFRAME_WEIGHTS.get(b.timeframe, 1.0) for b in biases)
    total_weight = sum(TIMEFRAME_WEIGHTS.get(b.timeframe, 1.0) for b in biases)
    confluence_score = weighted_sum / total_weight if total_weight > 0 else 0.0

    overall_bias = "neutral"
    if confluence_score > 0.15:
        overall_bias = "bullish"
    elif confluence_score < -0.15:
        overall_bias = "bearish"

    agreeing = sum(1 for b in biases if b.bias == overall_bias)
    confluence_pct = (agreeing / len(biases)) * 100
    is_strong_confluence = agreeing == len(biases) and overall_bias != "neutral"

    return MTFConfluenceResult(
        timeframe_biases=biases,
        confluence_score=round(confluence_score, 3),
        confluence_pct=round(confluence_pct, 1),
        overall_bias=overall_bias,
        is_strong_confluence=is_strong_confluence,
    )
