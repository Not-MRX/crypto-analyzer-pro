"""
risk/risk_manager.py
=======================
إدارة المخاطر الديناميكية القائمة على ATR (Average True Range):

الفلسفة: بدل استخدام نسبة % ثابتة لوقف الخسارة (لا تناسب كل العملات
والفريمات)، نستخدم التذبذب الفعلي للعملة (ATR) لتحديد مسافة وقف
الخسارة والأهداف - عملة متقلبة جدًا تحصل على وقف أوسع نسبيًا، وعملة
هادئة تحصل على وقف أضيق، بما يحمي رأس المال دون إخراج الصفقة بضجيج
طبيعي في السعر.

المخرجات:
- وقف الخسارة (Stop Loss) = سعر الدخول ± (ATR × RISK_ATR_SL_MULTIPLIER)
- 3 أهداف (Take Profit 1/2/3) بأضعاف مختلفة من ATR (RISK_ATR_TP_MULTIPLIERS)
- نسبة المخاطرة إلى العائد (Risk/Reward) لكل هدف
- حجم المركز المقترح بناءً على % مخاطرة من رأس المال المدخل
"""
from __future__ import annotations

from dataclasses import dataclass, field

from crypto_analysis_system.config import (
    RISK_ATR_SL_MULTIPLIER,
    RISK_ATR_TP_MULTIPLIERS,
    RISK_MAX_ACCOUNT_RISK_PCT,
)


@dataclass
class TakeProfitLevel:
    level: int
    price: float
    atr_multiple: float
    risk_reward_ratio: float


@dataclass
class RiskManagementPlan:
    direction: str          # "long" | "short"
    entry_price: float
    stop_loss: float
    atr_value: float
    take_profits: list[TakeProfitLevel] = field(default_factory=list)
    suggested_position_size: float | None = None   # بوحدة الأصل (مثل عدد وحدات BTC)
    risk_amount: float | None = None                # بوحدة العملة (مثل USDT)

    def summary(self) -> str:
        tp_txt = ", ".join(f"TP{tp.level}={tp.price:.4f} (R:R {tp.risk_reward_ratio:.1f})" for tp in self.take_profits)
        return (
            f"خطة المخاطرة ({'شراء' if self.direction=='long' else 'بيع'}): "
            f"دخول {self.entry_price:.4f} | وقف الخسارة {self.stop_loss:.4f} | {tp_txt}"
        )


def build_risk_plan(
    entry_price: float,
    atr_value: float,
    direction: str = "long",
    account_balance: float | None = None,
    risk_pct: float = RISK_MAX_ACCOUNT_RISK_PCT,
    sl_multiplier: float = RISK_ATR_SL_MULTIPLIER,
    tp_multipliers: list[float] = RISK_ATR_TP_MULTIPLIERS,
) -> RiskManagementPlan:
    """يبني خطة مخاطرة كاملة بناءً على ATR الحالي وسعر الدخول.

    Args:
        entry_price: سعر الدخول المخطَّط للصفقة.
        atr_value: قيمة ATR الحالية (بنفس وحدة السعر).
        direction: "long" (شراء) أو "short" (بيع).
        account_balance: رأس المال الكلي (اختياري) لحساب حجم المركز المقترح.
        risk_pct: النسبة % من رأس المال المقبول المخاطرة بها في هذه الصفقة.
        sl_multiplier: عدد أضعاف ATR لمسافة وقف الخسارة.
        tp_multipliers: قائمة أضعاف ATR لكل هدف (TP1, TP2, TP3...).
    """
    if direction not in ("long", "short"):
        raise ValueError("direction يجب أن تكون 'long' أو 'short'")
    if atr_value <= 0:
        raise ValueError("قيمة ATR يجب أن تكون أكبر من صفر لحساب خطة مخاطرة صالحة.")

    sl_distance = atr_value * sl_multiplier
    stop_loss = entry_price - sl_distance if direction == "long" else entry_price + sl_distance

    take_profits: list[TakeProfitLevel] = []
    for i, mult in enumerate(tp_multipliers, start=1):
        tp_distance = atr_value * mult
        tp_price = entry_price + tp_distance if direction == "long" else entry_price - tp_distance
        risk_reward = tp_distance / sl_distance if sl_distance > 0 else 0.0
        take_profits.append(TakeProfitLevel(level=i, price=tp_price, atr_multiple=mult, risk_reward_ratio=round(risk_reward, 2)))

    suggested_position_size = None
    risk_amount = None
    if account_balance is not None and account_balance > 0:
        risk_amount = account_balance * (risk_pct / 100)
        # حجم المركز (بوحدة الأصل) = المبلغ المخاطر به / مسافة وقف الخسارة بالسعر
        suggested_position_size = risk_amount / sl_distance if sl_distance > 0 else None

    return RiskManagementPlan(
        direction=direction, entry_price=entry_price, stop_loss=stop_loss, atr_value=atr_value,
        take_profits=take_profits, suggested_position_size=suggested_position_size, risk_amount=risk_amount,
    )
