"""
analysis/orderflow.py
========================
تحليل تدفق الأوامر (Order Flow) من دفتر الأوامر اللحظي (Order Book
Depth) على Binance:

1. اختلال دفتر الأوامر (Order Book Imbalance): مقارنة إجمالي حجم
   الشراء (bids) بإجمالي حجم البيع (asks) ضمن نطاق سعري معيّن حول
   السعر الحالي، للكشف عن ضغط الشراء/البيع الحقيقي اللحظي.
2. جدران السيولة (Liquidity Walls): مستويات سعرية تحتوي على كمية
   ضخمة غير طبيعية من أوامر الشراء أو البيع مقارنة بالمتوسط، والتي
   تُعتبر مناطق دعم/مقاومة قوية لحظيًا (قد تمتصّ الحركة أو تعكسها).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

WALL_STD_MULTIPLIER = 3.0  # عتبة اعتبار مستوى سعري "جدار سيولة" (أضعاف الانحراف المعياري)


@dataclass
class LiquidityWall:
    price: float
    quantity: float
    side: str  # "bid" | "ask"


@dataclass
class OrderFlowResult:
    imbalance_ratio: float          # > 0 يعني غلبة شراء، < 0 يعني غلبة بيع (نطاق تقريبي -1..+1)
    total_bid_volume: float
    total_ask_volume: float
    liquidity_walls: list[LiquidityWall] = field(default_factory=list)
    bias: str = "neutral"           # "bullish" | "bearish" | "neutral"

    def summary(self) -> str:
        direction = {"bullish": "ضغط شراء يفوق البيع", "bearish": "ضغط بيع يفوق الشراء", "neutral": "توازن نسبي"}
        walls_txt = f"{len(self.liquidity_walls)} جدار سيولة مرصود" if self.liquidity_walls else "لا توجد جدران سيولة واضحة"
        return f"تدفق الأوامر: {direction[self.bias]} (اختلال {self.imbalance_ratio:+.2f}) | {walls_txt}"


def analyze_order_flow(order_book: dict, price_range_pct: float = 2.0) -> OrderFlowResult:
    """يحلل دفتر أوامر خام (bids/asks كقوائم [(price, qty), ...]) ضمن
    نطاق `price_range_pct`% حول أفضل سعر شراء/بيع.

    Args:
        order_book: dict فيه "bids" و "asks"، كل منها list[(price, qty)].
        price_range_pct: نسبة % حول السعر الحالي لتحديد نطاق التحليل
                          (تجاهل الأوامر البعيدة جدًا التي لا تعكس ضغطًا لحظيًا).
    """
    bids = order_book.get("bids", [])
    asks = order_book.get("asks", [])
    if not bids or not asks:
        return OrderFlowResult(imbalance_ratio=0.0, total_bid_volume=0.0, total_ask_volume=0.0, bias="neutral")

    best_bid = bids[0][0]
    best_ask = asks[0][0]
    mid_price = (best_bid + best_ask) / 2

    price_floor = mid_price * (1 - price_range_pct / 100)
    price_ceiling = mid_price * (1 + price_range_pct / 100)

    relevant_bids = [(p, q) for p, q in bids if p >= price_floor]
    relevant_asks = [(p, q) for p, q in asks if p <= price_ceiling]

    total_bid_volume = sum(q for _, q in relevant_bids)
    total_ask_volume = sum(q for _, q in relevant_asks)
    total_volume = total_bid_volume + total_ask_volume

    imbalance_ratio = 0.0 if total_volume == 0 else (total_bid_volume - total_ask_volume) / total_volume

    bias = "neutral"
    if imbalance_ratio > 0.15:
        bias = "bullish"
    elif imbalance_ratio < -0.15:
        bias = "bearish"

    walls = _detect_liquidity_walls(relevant_bids, relevant_asks)

    return OrderFlowResult(
        imbalance_ratio=round(imbalance_ratio, 3),
        total_bid_volume=round(total_bid_volume, 4),
        total_ask_volume=round(total_ask_volume, 4),
        liquidity_walls=walls,
        bias=bias,
    )


def _detect_liquidity_walls(
    bids: list[tuple[float, float]], asks: list[tuple[float, float]],
    std_multiplier: float = WALL_STD_MULTIPLIER,
) -> list[LiquidityWall]:
    """يكتشف مستويات سعرية بكمية أوامر شاذة (outlier) مقارنة بالمتوسط
    والانحراف المعياري لبقية المستويات في نفس الجانب."""
    walls: list[LiquidityWall] = []

    for side_name, levels in (("bid", bids), ("ask", asks)):
        if len(levels) < 5:
            continue
        quantities = np.array([q for _, q in levels])
        mean_q = quantities.mean()
        std_q = quantities.std()
        if std_q == 0:
            continue
        threshold = mean_q + std_multiplier * std_q
        for price, qty in levels:
            if qty >= threshold:
                walls.append(LiquidityWall(price=price, quantity=qty, side=side_name))

    walls.sort(key=lambda w: w.quantity, reverse=True)
    return walls[:10]
