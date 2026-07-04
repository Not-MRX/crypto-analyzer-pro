"""
analysis/smc.py
==================
مدرسة Smart Money Concepts (SMC) & Price Action:
- هيكل السوق (Market Structure): Swing Highs/Lows, BOS (Break of Structure),
  CHoCH (Change of Character).
- Order Blocks: آخر شمعة معاكسة قبل حركة سعرية قوية (منطقة تجميع/توزيع
  مؤسساتي مفترضة).
- Fair Value Gaps (FVG): الفجوات السعرية بين 3 شموع متتالية.

هذه المدرسة تحاول "تتبع أموال المؤسسات" عبر قراءة أثر حركتها في
البنية السعرية، بدلاً من الاعتماد على مؤشرات متأخرة.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

import numpy as np
import pandas as pd

from crypto_analysis_system.config import FVG_MIN_GAP_PCT, ORDER_BLOCK_LOOKBACK, SWING_LOOKBACK


class SwingType(str, Enum):
    HIGH = "high"
    LOW = "low"


class StructureEvent(str, Enum):
    BOS_BULLISH = "bos_bullish"     # كسر هيكل صعودي (استمرار الاتجاه الصاعد)
    BOS_BEARISH = "bos_bearish"     # كسر هيكل هبوطي (استمرار الاتجاه الهابط)
    CHOCH_BULLISH = "choch_bullish"  # تغيّر الطابع من هابط إلى صاعد (انعكاس محتمل)
    CHOCH_BEARISH = "choch_bearish"  # تغيّر الطابع من صاعد إلى هابط (انعكاس محتمل)


@dataclass
class SwingPoint:
    index: pd.Timestamp
    price: float
    kind: SwingType


@dataclass
class OrderBlock:
    index: pd.Timestamp
    top: float
    bottom: float
    bias: str  # "bullish" (منطقة طلب) أو "bearish" (منطقة عرض)
    mitigated: bool = False  # هل تم اختبار السعر لهذه المنطقة مجددًا؟


@dataclass
class FairValueGap:
    index: pd.Timestamp
    top: float
    bottom: float
    bias: str  # "bullish" أو "bearish"
    filled: bool = False


@dataclass
class SMCAnalysisResult:
    swing_points: list[SwingPoint] = field(default_factory=list)
    structure_events: list[tuple[pd.Timestamp, StructureEvent]] = field(default_factory=list)
    order_blocks: list[OrderBlock] = field(default_factory=list)
    fvgs: list[FairValueGap] = field(default_factory=list)
    market_bias: str = "neutral"  # "bullish" | "bearish" | "neutral"
    last_event: StructureEvent | None = None

    def summary(self) -> str:
        labels = {
            StructureEvent.BOS_BULLISH: "استمرار صعودي (BOS صعودي)",
            StructureEvent.BOS_BEARISH: "استمرار هبوطي (BOS هبوطي)",
            StructureEvent.CHOCH_BULLISH: "تغيّر طابع صعودي (CHoCH) - انعكاس محتمل للأعلى",
            StructureEvent.CHOCH_BEARISH: "تغيّر طابع هبوطي (CHoCH) - انعكاس محتمل للأسفل",
        }
        event_txt = labels.get(self.last_event, "لا يوجد حدث هيكلي واضح حديثًا")
        return f"هيكل السوق: {event_txt} | {len(self.order_blocks)} Order Block نشط | {len(self.fvgs)} FVG غير معبأة"


def _find_swing_points(df: pd.DataFrame, lookback: int = SWING_LOOKBACK) -> list[SwingPoint]:
    """يحدد القمم والقيعان المحلية (Swing Highs/Lows) بمقارنة كل شمعة
    بـ `lookback` شمعة على يسارها ويمينها."""
    highs, lows = df["high"].values, df["low"].values
    n = len(df)
    swings: list[SwingPoint] = []
    for i in range(lookback, n - lookback):
        window_high = highs[i - lookback : i + lookback + 1]
        window_low = lows[i - lookback : i + lookback + 1]
        if highs[i] == window_high.max():
            swings.append(SwingPoint(df.index[i], float(highs[i]), SwingType.HIGH))
        if lows[i] == window_low.min():
            swings.append(SwingPoint(df.index[i], float(lows[i]), SwingType.LOW))
    swings.sort(key=lambda s: s.index)
    return swings


def _detect_structure_events(swings: list[SwingPoint]) -> list[tuple[pd.Timestamp, StructureEvent]]:
    """يستنتج أحداث BOS/CHoCH من تتابع القمم والقيعان.

    المنطق المبسّط (المعتمد في مدرسة SMC):
    - اتجاه صاعد = قمم وقيعان متصاعدة (Higher Highs / Higher Lows).
    - BOS صعودي = كسر آخر قمة أعلى ونحن في اتجاه صاعد (استمرار).
    - CHoCH صعودي = كسر آخر قمة أعلى ونحن كنا في اتجاه هابط (انعكاس).
    - وبالمثل للاتجاه الهابط.
    """
    events: list[tuple[pd.Timestamp, StructureEvent]] = []
    highs = [s for s in swings if s.kind == SwingType.HIGH]
    lows = [s for s in swings if s.kind == SwingType.LOW]
    if len(highs) < 2 or len(lows) < 2:
        return events

    trend = "unknown"
    # نمرّ على كل نقطة تأرجح بترتيبها الزمني، ونحدّث الاتجاه عند كسر آخر قمة/قاع مرجعي
    last_high = highs[0].price
    last_low = lows[0].price

    combined = sorted(swings, key=lambda s: s.index)
    for s in combined:
        if s.kind == SwingType.HIGH:
            if s.price > last_high:
                if trend == "bearish":
                    events.append((s.index, StructureEvent.CHOCH_BULLISH))
                    trend = "bullish"
                elif trend == "bullish":
                    events.append((s.index, StructureEvent.BOS_BULLISH))
                elif trend == "unknown":
                    trend = "bullish"
                last_high = s.price
        else:  # LOW
            if s.price < last_low:
                if trend == "bullish":
                    events.append((s.index, StructureEvent.CHOCH_BEARISH))
                    trend = "bearish"
                elif trend == "bearish":
                    events.append((s.index, StructureEvent.BOS_BEARISH))
                elif trend == "unknown":
                    trend = "bearish"
                last_low = s.price
    return events


def _detect_order_blocks(df: pd.DataFrame, lookback: int = ORDER_BLOCK_LOOKBACK) -> list[OrderBlock]:
    """يبحث عن Order Blocks: آخر شمعة هابطة قبل ارتفاع قوي (Order Block
    صعودي/منطقة طلب)، أو آخر شمعة صاعدة قبل انخفاض قوي (منطقة عرض).

    "حركة قوية" تُعرّف هنا بأنها شمعة يتجاوز مداها (high-low) 1.5x
    من متوسط مدى آخر 20 شمعة - إشارة على دخول سيولة مؤسساتية.
    """
    recent = df.tail(lookback).copy()
    recent["range"] = recent["high"] - recent["low"]
    avg_range = recent["range"].rolling(20, min_periods=5).mean()

    blocks: list[OrderBlock] = []
    closes, opens = recent["close"].values, recent["open"].values
    highs, lows = recent["high"].values, recent["low"].values
    ranges = recent["range"].values
    avg_range_vals = avg_range.values

    for i in range(1, len(recent) - 1):
        if np.isnan(avg_range_vals[i]) or avg_range_vals[i] == 0:
            continue
        is_strong_move = ranges[i] > 1.5 * avg_range_vals[i]
        if not is_strong_move:
            continue
        candle_bullish = closes[i] > opens[i]
        prev_bearish = closes[i - 1] < opens[i - 1]
        prev_bullish = closes[i - 1] > opens[i - 1]

        if candle_bullish and prev_bearish:
            blocks.append(OrderBlock(
                index=recent.index[i - 1], top=float(opens[i - 1]), bottom=float(lows[i - 1]),
                bias="bullish",
            ))
        elif (not candle_bullish) and prev_bullish:
            blocks.append(OrderBlock(
                index=recent.index[i - 1], top=float(highs[i - 1]), bottom=float(opens[i - 1]),
                bias="bearish",
            ))

    # تحديد ما إذا كانت المنطقة قد "استُهلكت" (mitigated) بحركة سعر لاحقة داخلها
    last_price = float(df["close"].iloc[-1])
    for b in blocks:
        if b.bottom <= last_price <= b.top:
            b.mitigated = True
    return blocks[-10:]  # نحتفظ بآخر 10 مناطق فقط لتفادي الازدحام


def _detect_fvgs(df: pd.DataFrame, min_gap_pct: float = FVG_MIN_GAP_PCT) -> list[FairValueGap]:
    """Fair Value Gap: فجوة بين شمعة 1 وشمعة 3 (لا تتقاطع الشمعة الوسطى معها).

    - FVG صعودية: low[i+1] > high[i-1]  (فجوة تُركت خلف حركة صاعدة سريعة).
    - FVG هبوطية: high[i+1] < low[i-1].
    """
    highs, lows, closes = df["high"].values, df["low"].values, df["close"].values
    fvgs: list[FairValueGap] = []
    for i in range(1, len(df) - 1):
        gap_up = lows[i + 1] - highs[i - 1]
        gap_down = lows[i - 1] - highs[i + 1]
        mid_price = closes[i]
        if gap_up > 0 and (gap_up / mid_price * 100) >= min_gap_pct:
            fvgs.append(FairValueGap(index=df.index[i], top=float(lows[i + 1]), bottom=float(highs[i - 1]), bias="bullish"))
        elif gap_down > 0 and (gap_down / mid_price * 100) >= min_gap_pct:
            fvgs.append(FairValueGap(index=df.index[i], top=float(lows[i - 1]), bottom=float(highs[i + 1]), bias="bearish"))

    last_price = float(df["close"].iloc[-1])
    for g in fvgs:
        if g.bottom <= last_price <= g.top:
            g.filled = True
    return [g for g in fvgs if not g.filled][-10:]


def analyze_smc(df: pd.DataFrame) -> SMCAnalysisResult:
    """المحرك الرئيسي لتحليل SMC: يجمع هيكل السوق + Order Blocks + FVGs."""
    if len(df) < (SWING_LOOKBACK * 2 + 10):
        raise ValueError("عدد الشموع غير كافٍ لتحليل SMC.")

    swings = _find_swing_points(df)
    events = _detect_structure_events(swings)
    order_blocks = _detect_order_blocks(df)
    fvgs = _detect_fvgs(df)

    last_event = events[-1][1] if events else None
    if last_event in (StructureEvent.BOS_BULLISH, StructureEvent.CHOCH_BULLISH):
        market_bias = "bullish"
    elif last_event in (StructureEvent.BOS_BEARISH, StructureEvent.CHOCH_BEARISH):
        market_bias = "bearish"
    else:
        market_bias = "neutral"

    return SMCAnalysisResult(
        swing_points=swings, structure_events=events, order_blocks=order_blocks,
        fvgs=fvgs, market_bias=market_bias, last_event=last_event,
    )
