"""
charting/apex_chart.py
=========================
محرك الرسوم البيانية "Apex Pro Chart": يولّد شارت شموع يابانية
احترافي (Plotly) موحّد يعرض في طبقات فوق بعضها:

- الشموع اليابانية الأساسية + حجم التداول.
- المتوسطات المتحركة (EMA 20/50/200).
- مستويات الدخول/وقف الخسارة/الأهداف (من risk_manager).
- مناطق Order Blocks وFVG (من SMC).
- نقاط النمط التوافقي X-A-B-C-D (من harmonic) إن وُجد.

تصميم داكن (Dark Theme) احترافي يشبه منصات التداول المتقدمة
(TradingView-like)، مناسب لواجهة Streamlit ذات الطابع الاحترافي.
"""
from __future__ import annotations

from typing import Any

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

DARK_THEME = {
    "bg_color": "#0e1117",
    "grid_color": "#1f2430",
    "text_color": "#e6e6e6",
    "bullish_candle": "#26a69a",
    "bearish_candle": "#ef5350",
    "ema_20": "#42a5f5",
    "ema_50": "#ffa726",
    "ema_200": "#ab47bc",
    "entry_line": "#ffffff",
    "sl_line": "#ef5350",
    "tp_line": "#26a69a",
    "order_block_bullish": "rgba(38,166,154,0.15)",
    "order_block_bearish": "rgba(239,83,80,0.15)",
    "fvg_bullish": "rgba(66,165,245,0.18)",
    "fvg_bearish": "rgba(255,167,38,0.18)",
}


def build_apex_pro_chart(
    df: pd.DataFrame,
    symbol: str = "",
    timeframe: str = "",
    smc_result: Any = None,
    harmonic_result: Any = None,
    risk_plan: Any = None,
    show_emas: bool = True,
) -> go.Figure:
    """يبني شارت Plotly متكامل بكل الطبقات المذكورة أعلاه.

    كل المعاملات الإضافية (smc_result, harmonic_result, risk_plan) اختيارية
    - إن تُركت None، يُرسم الشارت الأساسي فقط بدون تراكب إضافي، مما يسمح
    باستخدام هذه الدالة حتى قبل تشغيل كل موديولات التحليل.
    """
    fig = make_subplots(
        rows=2, cols=1, shared_xaxes=True, row_heights=[0.78, 0.22], vertical_spacing=0.02,
    )

    fig.add_trace(go.Candlestick(
        x=df.index, open=df["open"], high=df["high"], low=df["low"], close=df["close"],
        name="السعر", increasing_line_color=DARK_THEME["bullish_candle"],
        decreasing_line_color=DARK_THEME["bearish_candle"],
    ), row=1, col=1)

    if show_emas:
        for period, color_key in [(20, "ema_20"), (50, "ema_50"), (200, "ema_200")]:
            if len(df) >= period:
                ema = df["close"].ewm(span=period, adjust=False).mean()
                fig.add_trace(go.Scatter(
                    x=df.index, y=ema, mode="lines", name=f"EMA {period}",
                    line=dict(color=DARK_THEME[color_key], width=1.2),
                ), row=1, col=1)

    volume_colors = [
        DARK_THEME["bullish_candle"] if c >= o else DARK_THEME["bearish_candle"]
        for o, c in zip(df["open"], df["close"])
    ]
    fig.add_trace(go.Bar(
        x=df.index, y=df["volume"], name="الحجم", marker_color=volume_colors, opacity=0.6,
    ), row=2, col=1)

    if smc_result is not None:
        _overlay_smc(fig, smc_result, df)

    if harmonic_result is not None:
        _overlay_harmonic(fig, harmonic_result)

    if risk_plan is not None:
        _overlay_risk_plan(fig, risk_plan, df)

    title = f"{symbol} - {timeframe}" if symbol else "Apex Pro Chart"
    fig.update_layout(
        title=dict(text=title, font=dict(color=DARK_THEME["text_color"], size=18)),
        template="plotly_dark",
        plot_bgcolor=DARK_THEME["bg_color"],
        paper_bgcolor=DARK_THEME["bg_color"],
        font=dict(color=DARK_THEME["text_color"]),
        xaxis_rangeslider_visible=False,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        margin=dict(l=40, r=40, t=60, b=30),
        height=700,
    )
    fig.update_xaxes(gridcolor=DARK_THEME["grid_color"])
    fig.update_yaxes(gridcolor=DARK_THEME["grid_color"])
    return fig


def _overlay_smc(fig: go.Figure, smc_result: Any, df: pd.DataFrame) -> None:
    """يرسم مستطيلات Order Blocks وFVG على الشارت الرئيسي."""
    x_end = df.index[-1]
    for ob in getattr(smc_result, "order_blocks", []):
        color = DARK_THEME["order_block_bullish"] if ob.bias == "bullish" else DARK_THEME["order_block_bearish"]
        fig.add_shape(
            type="rect", x0=ob.index, x1=x_end, y0=ob.bottom, y1=ob.top,
            fillcolor=color, line=dict(width=0), layer="below", row=1, col=1,
        )

    for fvg in getattr(smc_result, "fvgs", []):
        color = DARK_THEME["fvg_bullish"] if fvg.bias == "bullish" else DARK_THEME["fvg_bearish"]
        fig.add_shape(
            type="rect", x0=fvg.index, x1=x_end, y0=fvg.bottom, y1=fvg.top,
            fillcolor=color, line=dict(width=0), layer="below", row=1, col=1,
        )


def _overlay_harmonic(fig: go.Figure, harmonic_result: Any) -> None:
    """يرسم خطوط X-A-B-C-D لأفضل نمط توافقي مكتشف."""
    patterns = getattr(harmonic_result, "patterns", [])
    if not patterns:
        return
    best = max(patterns, key=lambda p: p.match_precision)
    xs = [pt[0] for pt in best.points.values()]
    ys = [pt[1] for pt in best.points.values()]
    labels = list(best.points.keys())

    fig.add_trace(go.Scatter(
        x=xs, y=ys, mode="lines+markers+text", text=labels, textposition="top center",
        name=f"نمط {best.name}", line=dict(color="#ffca28", width=1.5, dash="dot"),
        marker=dict(size=7, color="#ffca28"),
    ), row=1, col=1)


def _overlay_risk_plan(fig: go.Figure, risk_plan: Any, df: pd.DataFrame) -> None:
    """يرسم خطوط أفقية للدخول/وقف الخسارة/الأهداف."""
    x_range = [df.index[0], df.index[-1]]

    fig.add_trace(go.Scatter(
        x=x_range, y=[risk_plan.entry_price] * 2, mode="lines", name="سعر الدخول",
        line=dict(color=DARK_THEME["entry_line"], width=1.5, dash="dash"),
    ), row=1, col=1)

    fig.add_trace(go.Scatter(
        x=x_range, y=[risk_plan.stop_loss] * 2, mode="lines", name="وقف الخسارة (SL)",
        line=dict(color=DARK_THEME["sl_line"], width=1.5, dash="dash"),
    ), row=1, col=1)

    for tp in risk_plan.take_profits:
        fig.add_trace(go.Scatter(
            x=x_range, y=[tp.price] * 2, mode="lines", name=f"TP{tp.level} (R:R {tp.risk_reward_ratio:.1f})",
            line=dict(color=DARK_THEME["tp_line"], width=1.2, dash="dot"),
        ), row=1, col=1)
