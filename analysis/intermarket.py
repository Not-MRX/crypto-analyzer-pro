"""
analysis/intermarket.py
==========================
الارتباط العالمي (Intermarket Analysis): ربط حركة العملة الرقمية
المحلَّلة بمؤشرات الاقتصاد الكلي:
- DXY (مؤشر الدولار): علاقة عكسية تاريخيًا مع البيتكوين/الكريبتو
  في أغلب الفترات (دولار قوي = ضغط على الأصول الخطرة).
- الذهب (Gold): يُنظر للبيتكوين أحيانًا كـ"ذهب رقمي"؛ ارتباط موجب
  في فترات التضخم/عدم اليقين، وسلبي في فترات "الهروب للجودة" التقليدي.
- S&P 500: الكريبتو يتحرك غالبًا كأصل مخاطرة مرتبط بأسهم التكنولوجيا
  (ارتباط موجب في أغلب الأحيان، خصوصًا في دورات "Risk On/Risk Off").

نحسب معامل ارتباط بيرسون (Pearson correlation) بين عوائد العملة
وعوائد كل مؤشر خلال نفس النافذة الزمنية، ونفسّر النتيجة سياقيًا.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from crypto_analysis_system.data.yahoo_client import yahoo_client


@dataclass
class IntermarketCorrelation:
    indicator: str          # "DXY" | "GOLD" | "SPX"
    correlation: float      # -1.0 .. +1.0
    interpretation: str


@dataclass
class IntermarketAnalysisResult:
    correlations: list[IntermarketCorrelation] = field(default_factory=list)
    macro_bias: str = "neutral"  # "supportive" | "headwind" | "neutral"

    def summary(self) -> str:
        if not self.correlations:
            return "تعذّر حساب الارتباط العالمي (بيانات المؤشرات الكلية غير متوفرة حاليًا)."
        labels = {"supportive": "بيئة كلية داعمة نسبيًا", "headwind": "بيئة كلية ضاغطة نسبيًا", "neutral": "بيئة كلية محايدة"}
        return f"الارتباط العالمي: {labels[self.macro_bias]}."


def _pearson_correlation(series_a: pd.Series, series_b: pd.Series) -> float | None:
    aligned = pd.concat([series_a, series_b], axis=1).dropna()
    if len(aligned) < 10:
        return None
    corr = aligned.iloc[:, 0].corr(aligned.iloc[:, 1])
    return None if pd.isna(corr) else float(corr)


def _interpret(indicator: str, corr: float) -> str:
    strength = "قوي" if abs(corr) >= 0.6 else "متوسط" if abs(corr) >= 0.3 else "ضعيف"
    direction = "موجب" if corr > 0 else "سالب" if corr < 0 else "معدوم"

    context = {
        "DXY": "ارتباط سالب مع الدولار يعني أن ضعف الدولار قد يدعم العملة والعكس صحيح."
               if corr < 0 else "ارتباط موجب غير معتاد مع الدولار - قد يشير لظروف سوق خاصة.",
        "GOLD": "تصرف العملة كـ'أصل ملاذ' مشابه للذهب." if corr > 0 else "تصرف العملة كأصل مخاطرة عكس الذهب.",
        "SPX": "العملة تتحرك مع الأسهم كأصل مخاطرة (Risk-On/Off)." if corr > 0 else "انفصال نسبي عن حركة الأسهم.",
    }
    return f"ارتباط {direction} {strength} ({corr:+.2f}) مع {indicator}. {context.get(indicator, '')}"


def analyze_intermarket(crypto_df: pd.DataFrame, period: str = "3mo") -> IntermarketAnalysisResult:
    """يحسب ارتباط عوائد العملة المحلَّلة بعوائد DXY/الذهب/S&P500.

    Args:
        crypto_df: بيانات OHLCV يومية أو قريبة منها للعملة (يُفضّل فريم 1d
                    لمطابقة تكرار بيانات الأسواق التقليدية).
        period: مدى البيانات التاريخية المطلوبة من Yahoo Finance.
    """
    crypto_returns = crypto_df["close"].pct_change().dropna()
    snapshot = yahoo_client.get_intermarket_snapshot(period=period)

    correlations: list[IntermarketCorrelation] = []
    for indicator, macro_df in snapshot.items():
        if macro_df.empty or "Close" not in macro_df.columns:
            continue
        macro_returns = macro_df["Close"].pct_change().dropna()
        # مطابقة الفهرس الزمني (قد تختلف الطوابع الزمنية بين البورصات التقليدية والكريبتو 24/7)
        macro_returns.index = pd.to_datetime(macro_returns.index).tz_localize(None)
        crypto_returns_local = crypto_returns.copy()
        crypto_returns_local.index = pd.to_datetime(crypto_returns_local.index).tz_localize(None)

        corr = _pearson_correlation(crypto_returns_local, macro_returns)
        if corr is None:
            continue
        correlations.append(IntermarketCorrelation(
            indicator=indicator, correlation=round(corr, 3), interpretation=_interpret(indicator, corr),
        ))

    if not correlations:
        return IntermarketAnalysisResult(correlations=[], macro_bias="neutral")

    dxy_corr = next((c.correlation for c in correlations if c.indicator == "DXY"), 0.0)
    spx_corr = next((c.correlation for c in correlations if c.indicator == "SPX"), 0.0)

    # بيئة داعمة تقريبًا = دولار ضعيف الارتباط العكسي واضح + ارتباط موجب بالأسهم (Risk-On سليم)
    supportive_score = (-dxy_corr) + spx_corr
    if supportive_score > 0.3:
        macro_bias = "supportive"
    elif supportive_score < -0.3:
        macro_bias = "headwind"
    else:
        macro_bias = "neutral"

    return IntermarketAnalysisResult(correlations=correlations, macro_bias=macro_bias)
