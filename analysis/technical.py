"""
analysis/technical.py
========================
التحليل الفني الكلاسيكي: المؤشرات الأساسية لتحديد الزخم والاتجاه.

المؤشرات المطبّقة:
- RSI (Relative Strength Index)
- MACD (Moving Average Convergence Divergence)
- المتوسطات المتحركة (EMA 20/50/100/200) وتقاطعاتها (Golden/Death Cross)
- Bollinger Bands
- ATR (Average True Range) - يُستخدم أيضًا في إدارة المخاطر
- تحليل الحجم (Volume) وحجم متوسط

كل الدوال تأخذ DataFrame بأعمدة OHLCV قياسية (open, high, low, close, volume)
وتعيد نتائج منظّمة (dict/DataFrame) بدون أي طباعة أو جانبيات (side effects).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from crypto_analysis_system.config import (
    ATR_PERIOD,
    BOLLINGER_PERIOD,
    BOLLINGER_STD,
    EMA_PERIODS,
    MACD_FAST,
    MACD_SIGNAL,
    MACD_SLOW,
    RSI_OVERBOUGHT,
    RSI_OVERSOLD,
    RSI_PERIOD,
)


def _wilder_smoothing(series: pd.Series, period: int) -> pd.Series:
    """التوسيط القياسي لـ Wilder (RMA): يتجاهل أي قيم NaN بداية السلسلة
    (مثل الصف الأول الناتج عن .diff())، ثم يبدأ بمتوسط بسيط لأول
    `period` قيمة **صالحة** (seed)، ثم يطبّق الصيغة التراكمية:
        avg[t] = (avg[t-1] * (period - 1) + value[t]) / period

    ملاحظة مهمة للدقة: هذا **ليس** مطابقًا لـ pandas `ewm(adjust=False)`
    المطبّق مباشرة من أول عنصر (يعطي نتائج مختلفة عن المرجع القياسي
    المستخدم في TradingView/StockCharts/Investopedia). كما يجب عدم
    استبدال NaN بصفر قبل الاستدعاء (يُفسد نافذة الـseed بإدخال قيمة
    مزيّفة) - تم اكتشاف وتصحيح هذا الخطأ بالتحقق مقابل مثال StockCharts
    المرجعي الموثّق (RSI: 70.46, 66.25, 66.48, 69.35, 66.29, 57.92, 62.88).
    """
    values = series.to_numpy(dtype=float)
    n = len(values)
    result = np.full(n, np.nan)

    valid_start = 0
    while valid_start < n and np.isnan(values[valid_start]):
        valid_start += 1
    if n - valid_start < period:
        return pd.Series(result, index=series.index)

    seed_idx = valid_start + period - 1
    result[seed_idx] = values[valid_start : valid_start + period].mean()
    for i in range(seed_idx + 1, n):
        result[i] = (result[i - 1] * (period - 1) + values[i]) / period
    return pd.Series(result, index=series.index)


def compute_rsi(close: pd.Series, period: int = RSI_PERIOD) -> pd.Series:
    """RSI بطريقة Wilder's smoothing الصحيحة والمعيارية (مطابقة لمرجع
    StockCharts/TradingView)، وليست ewm(adjust=False) المبسّطة."""
    delta = close.diff()  # الصف الأول NaN (لا يوجد إغلاق سابق) - يُترك كما هو عمدًا
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = _wilder_smoothing(gain, period)
    avg_loss = _wilder_smoothing(loss, period)
    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    return rsi.fillna(50)


def compute_macd(
    close: pd.Series, fast: int = MACD_FAST, slow: int = MACD_SLOW, signal: int = MACD_SIGNAL
) -> pd.DataFrame:
    ema_fast = close.ewm(span=fast, adjust=False).mean()
    ema_slow = close.ewm(span=slow, adjust=False).mean()
    macd_line = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=signal, adjust=False).mean()
    histogram = macd_line - signal_line
    return pd.DataFrame({"macd": macd_line, "signal": signal_line, "histogram": histogram})


def compute_emas(close: pd.Series, periods: list[int] = EMA_PERIODS) -> pd.DataFrame:
    return pd.DataFrame({f"ema_{p}": close.ewm(span=p, adjust=False).mean() for p in periods})


def compute_bollinger_bands(
    close: pd.Series, period: int = BOLLINGER_PERIOD, num_std: float = BOLLINGER_STD
) -> pd.DataFrame:
    mid = close.rolling(period).mean()
    std = close.rolling(period).std()
    upper = mid + num_std * std
    lower = mid - num_std * std
    width_pct = (upper - lower) / mid.replace(0, np.nan) * 100
    return pd.DataFrame({"bb_mid": mid, "bb_upper": upper, "bb_lower": lower, "bb_width_pct": width_pct})


def compute_atr(df: pd.DataFrame, period: int = ATR_PERIOD) -> pd.Series:
    """Average True Range - يُستخدم لقياس التذبذب وإدارة المخاطر.

    يستخدم توسيط Wilder القياسي (نفس منطق RSI أعلاه) بدل ewm بسيطة،
    لأن ATR أساسي لدقة خطة إدارة المخاطر (SL/TP)."""
    high, low, close = df["high"], df["low"], df["close"]
    prev_close = close.shift(1)
    tr = pd.concat([
        high - low,
        (high - prev_close).abs(),
        (low - prev_close).abs(),
    ], axis=1).max(axis=1)
    tr.iloc[0] = (high.iloc[0] - low.iloc[0])  # الشمعة الأولى: لا يوجد إغلاق سابق
    return _wilder_smoothing(tr, period)


def compute_volume_profile_simple(df: pd.DataFrame, window: int = 20) -> pd.DataFrame:
    """متوسط الحجم المتحرك ونسبة الحجم الحالي منه (لرصد اهتمام غير طبيعي)."""
    avg_volume = df["volume"].rolling(window).mean()
    volume_ratio = df["volume"] / avg_volume.replace(0, np.nan)
    return pd.DataFrame({"avg_volume": avg_volume, "volume_ratio": volume_ratio})


@dataclass
class TechnicalSignal:
    indicator: str
    signal: str      # "bullish" | "bearish" | "neutral"
    strength: float  # 0.0 - 1.0
    detail: str


@dataclass
class TechnicalAnalysisResult:
    dataframe: pd.DataFrame                  # DataFrame الأصلي + كل المؤشرات المحسوبة
    signals: list[TechnicalSignal] = field(default_factory=list)
    overall_bias: str = "neutral"            # "bullish" | "bearish" | "neutral"
    overall_score: float = 0.0               # -1.0 (هبوطي قوي) إلى +1.0 (صعودي قوي)

    def summary(self) -> str:
        direction = {"bullish": "صعودي", "bearish": "هبوطي", "neutral": "محايد"}[self.overall_bias]
        return f"التحليل الفني: {direction} (قوة الإشارة: {self.overall_score:+.2f})"


def analyze_technical(df: pd.DataFrame) -> TechnicalAnalysisResult:
    """يشغّل كل المؤشرات الفنية الكلاسيكية ويولّد توصية موحّدة.

    Args:
        df: DataFrame بأعمدة open, high, low, close, volume (مؤشر زمني).

    Returns:
        TechnicalAnalysisResult يحوي DataFrame الموسّع بالمؤشرات + قائمة
        إشارات مفسّرة + انحياز عام (bullish/bearish/neutral) ودرجة قوته.
    """
    if len(df) < max(EMA_PERIODS) + 5:
        raise ValueError("عدد الشموع غير كافٍ لحساب كل المؤشرات الفنية (يُفضّل 210+ شمعة).")

    out = df.copy()
    out["rsi"] = compute_rsi(out["close"])
    macd_df = compute_macd(out["close"])
    out = out.join(macd_df)
    ema_df = compute_emas(out["close"])
    out = out.join(ema_df)
    bb_df = compute_bollinger_bands(out["close"])
    out = out.join(bb_df)
    out["atr"] = compute_atr(out)
    vol_df = compute_volume_profile_simple(out)
    out = out.join(vol_df)

    last = out.iloc[-1]
    prev = out.iloc[-2]
    signals: list[TechnicalSignal] = []

    # --- RSI ---
    if last["rsi"] >= RSI_OVERBOUGHT:
        signals.append(TechnicalSignal("RSI", "bearish", min((last["rsi"] - RSI_OVERBOUGHT) / 30, 1.0),
                                         f"RSI في منطقة تشبع شرائي ({last['rsi']:.1f})"))
    elif last["rsi"] <= RSI_OVERSOLD:
        signals.append(TechnicalSignal("RSI", "bullish", min((RSI_OVERSOLD - last["rsi"]) / 30, 1.0),
                                         f"RSI في منطقة تشبع بيعي ({last['rsi']:.1f})"))
    else:
        # زخم متوسط: نعتبره تأكيديًا خفيفًا حسب موضعه من 50
        strength = abs(last["rsi"] - 50) / 50
        bias = "bullish" if last["rsi"] > 50 else "bearish"
        signals.append(TechnicalSignal("RSI", bias, strength * 0.4, f"RSI عند {last['rsi']:.1f}"))

    # --- MACD ---
    macd_cross_up = prev["macd"] <= prev["signal"] and last["macd"] > last["signal"]
    macd_cross_down = prev["macd"] >= prev["signal"] and last["macd"] < last["signal"]
    if macd_cross_up:
        signals.append(TechnicalSignal("MACD", "bullish", 0.8, "تقاطع MACD صعودي حديث فوق خط الإشارة"))
    elif macd_cross_down:
        signals.append(TechnicalSignal("MACD", "bearish", 0.8, "تقاطع MACD هبوطي حديث تحت خط الإشارة"))
    else:
        bias = "bullish" if last["histogram"] > 0 else "bearish"
        signals.append(TechnicalSignal("MACD", bias, min(abs(last["histogram"]) / (out["close"].std() + 1e-9), 1.0) * 0.5,
                                         f"هيستوغرام MACD {'إيجابي' if last['histogram']>0 else 'سلبي'}"))

    # --- المتوسطات المتحركة (اتجاه) ---
    ema20, ema50, ema200 = last["ema_20"], last["ema_50"], last.get("ema_200", np.nan)
    if ema20 > ema50 > (ema200 if not np.isnan(ema200) else -np.inf):
        signals.append(TechnicalSignal("EMA_Trend", "bullish", 0.7, "ترتيب صعودي للمتوسطات (EMA20>EMA50>EMA200)"))
    elif ema20 < ema50 < (ema200 if not np.isnan(ema200) else np.inf):
        signals.append(TechnicalSignal("EMA_Trend", "bearish", 0.7, "ترتيب هبوطي للمتوسطات (EMA20<EMA50<EMA200)"))
    else:
        signals.append(TechnicalSignal("EMA_Trend", "neutral", 0.2, "المتوسطات متشابكة (سوق عرضي)"))

    golden_cross = prev["ema_50"] <= prev.get("ema_200", np.inf) and last["ema_50"] > last.get("ema_200", -np.inf)
    death_cross = prev["ema_50"] >= prev.get("ema_200", -np.inf) and last["ema_50"] < last.get("ema_200", np.inf)
    if golden_cross:
        signals.append(TechnicalSignal("Golden_Cross", "bullish", 0.9, "تقاطع ذهبي حديث (EMA50 يعبر فوق EMA200)"))
    elif death_cross:
        signals.append(TechnicalSignal("Golden_Cross", "bearish", 0.9, "تقاطع الموت حديث (EMA50 يعبر تحت EMA200)"))

    # --- Bollinger Bands ---
    if last["close"] >= last["bb_upper"]:
        signals.append(TechnicalSignal("Bollinger", "bearish", 0.6, "السعر عند/فوق النطاق العلوي لبولينجر (احتمال ارتداد)"))
    elif last["close"] <= last["bb_lower"]:
        signals.append(TechnicalSignal("Bollinger", "bullish", 0.6, "السعر عند/تحت النطاق السفلي لبولينجر (احتمال ارتداد)"))
    else:
        signals.append(TechnicalSignal("Bollinger", "neutral", 0.1, "السعر داخل نطاق بولينجر الطبيعي"))

    if last["bb_width_pct"] < out["bb_width_pct"].rolling(50).mean().iloc[-1] * 0.5:
        signals.append(TechnicalSignal("Bollinger_Squeeze", "neutral", 0.3,
                                         "انضغاط نطاق بولينجر - احتمال انفجار تذبذب قريب"))

    # --- الحجم ---
    if last["volume_ratio"] > 1.5:
        vol_bias = "bullish" if last["close"] > prev["close"] else "bearish"
        signals.append(TechnicalSignal("Volume", vol_bias, min((last["volume_ratio"] - 1) / 3, 1.0),
                                         f"حجم تداول مرتفع ({last['volume_ratio']:.1f}x المتوسط) يدعم الحركة الأخيرة"))

    # --- الدرجة الإجمالية (متوسط مرجّح بالقوة) ---
    bullish_score = sum(s.strength for s in signals if s.signal == "bullish")
    bearish_score = sum(s.strength for s in signals if s.signal == "bearish")
    total = bullish_score + bearish_score
    overall_score = 0.0 if total == 0 else (bullish_score - bearish_score) / total
    overall_bias = "neutral"
    if overall_score > 0.15:
        overall_bias = "bullish"
    elif overall_score < -0.15:
        overall_bias = "bearish"

    return TechnicalAnalysisResult(
        dataframe=out, signals=signals, overall_bias=overall_bias, overall_score=round(overall_score, 3)
    )
