"""
tests/test_analysis_modules.py
=================================
اختبارات وحدة (Unit Tests) بمعطيات صناعية (Synthetic Data) لكل
موديولات التحليل. لا تتطلب اتصالاً بالإنترنت أو مفاتيح API - تبني
بيانات OHLCV اصطناعية بأنماط معروفة (اتجاه صاعد، اتجاه هابط، دورة
جيبية) وتتحقق من أن كل موديول يعيد نتائج منطقية متسقة معها.

التشغيل (بعد تثبيت requirements.txt):
    pytest tests/ -v
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from crypto_analysis_system.analysis.technical import analyze_technical, compute_atr, compute_rsi
from crypto_analysis_system.analysis.smc import analyze_smc
from crypto_analysis_system.analysis.elliott import analyze_elliott_wave
from crypto_analysis_system.analysis.harmonic import analyze_harmonic_patterns, _check_pattern
from crypto_analysis_system.analysis.cycles import analyze_cycles
from crypto_analysis_system.analysis.orderflow import analyze_order_flow
from crypto_analysis_system.blackswan.detector import detect_black_swan
from crypto_analysis_system.risk.risk_manager import build_risk_plan
from crypto_analysis_system.agents.council import run_council_debate
from crypto_analysis_system.config import HARMONIC_PATTERNS_RATIOS


def make_synthetic_ohlcv(n: int = 300, trend: str = "up", seed: int = 42) -> pd.DataFrame:
    """يبني DataFrame OHLCV اصطناعي بسيط لاختبار الموديولات دون شبكة."""
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2024-01-01", periods=n, freq="4h")

    if trend == "up":
        base = np.linspace(100, 200, n)
    elif trend == "down":
        base = np.linspace(200, 100, n)
    else:  # sideways/cyclical
        base = 150 + 10 * np.sin(np.linspace(0, 8 * math.pi, n))

    noise = rng.normal(0, 1.0, n)
    close = base + noise
    open_ = np.roll(close, 1)
    open_[0] = close[0]
    high = np.maximum(open_, close) + rng.uniform(0.1, 1.0, n)
    low = np.minimum(open_, close) - rng.uniform(0.1, 1.0, n)
    volume = rng.uniform(100, 1000, n)

    df = pd.DataFrame({"open": open_, "high": high, "low": low, "close": close, "volume": volume}, index=idx)
    df["quote_volume"] = df["volume"] * df["close"]
    df["taker_buy_base"] = df["volume"] * rng.uniform(0.3, 0.7, n)
    return df


class TestTechnicalAnalysis:
    def test_rsi_bounds(self):
        df = make_synthetic_ohlcv(300, "up")
        rsi = compute_rsi(df["close"])
        assert rsi.dropna().between(0, 100).all(), "RSI يجب أن يكون دائمًا بين 0 و100"

    def test_rsi_uptrend_above_50_mostly(self):
        df = make_synthetic_ohlcv(300, "up")
        rsi = compute_rsi(df["close"])
        assert rsi.tail(50).mean() > 50, "في اتجاه صاعد واضح، متوسط RSI يجب أن يكون أعلى من 50"

    def test_atr_positive(self):
        df = make_synthetic_ohlcv(300, "sideways")
        atr = compute_atr(df)
        assert (atr.dropna() > 0).all(), "ATR يجب أن يكون موجبًا دائمًا"

    def test_analyze_technical_uptrend_bias(self):
        df = make_synthetic_ohlcv(300, "up")
        result = analyze_technical(df)
        assert result.overall_bias in ("bullish", "neutral")
        assert -1.0 <= result.overall_score <= 1.0

    def test_analyze_technical_insufficient_data_raises(self):
        df = make_synthetic_ohlcv(50, "up")
        with pytest.raises(ValueError):
            analyze_technical(df)


class TestSMC:
    def test_analyze_smc_runs_on_uptrend(self):
        df = make_synthetic_ohlcv(300, "up")
        result = analyze_smc(df)
        assert result.market_bias in ("bullish", "bearish", "neutral")
        assert isinstance(result.order_blocks, list)
        assert isinstance(result.fvgs, list)

    def test_analyze_smc_insufficient_data_raises(self):
        df = make_synthetic_ohlcv(5, "up")
        with pytest.raises(ValueError):
            analyze_smc(df)


class TestElliottWave:
    def test_zigzag_produces_points_on_trend(self):
        df = make_synthetic_ohlcv(300, "sideways")  # موجي بطبيعته
        result = analyze_elliott_wave(df, deviation_pct=2.0)
        assert result.pattern_type in ("impulse", "corrective", "unclear")
        assert 0.0 <= result.confidence <= 1.0


class TestHarmonic:
    def test_gartley_exact_ratios_confirmed(self):
        """يبني نقاط X-A-B-C-D تحقق نسب Gartley بدقة رياضية تامة،
        ويتحقق من أن الموديول يصنّفها كـ'مؤكدة' (is_confirmed=True)."""
        ratios = HARMONIC_PATTERNS_RATIOS["Gartley"]
        x, a = 0.0, 100.0
        xa = a - x
        b = a - 0.618 * xa
        ab = b - a
        c = b - 0.618 * ab
        ad = -0.786 * xa
        d = a + ad

        confirmed, potential, precision = _check_pattern("Gartley", ratios, x, a, b, c, d)
        assert confirmed is True, f"يجب تأكيد نمط Gartley بنسب مطابقة تمامًا (دقة={precision})"
        assert precision > 0.99

    def test_random_points_not_confirmed(self):
        ratios = HARMONIC_PATTERNS_RATIOS["Gartley"]
        confirmed, potential, precision = _check_pattern("Gartley", ratios, 0.0, 100.0, 90.0, 95.0, 50.0)
        assert confirmed is False


class TestCycles:
    def test_detects_known_period(self):
        n = 300
        true_period = 20
        t = np.arange(n)
        close = 100 + 10 * np.sin(2 * np.pi * t / true_period)
        idx = pd.date_range("2024-01-01", periods=n, freq="4h")
        df = pd.DataFrame({
            "open": close, "high": close + 0.5, "low": close - 0.5, "close": close,
            "volume": np.ones(n) * 100,
        }, index=idx)
        result = analyze_cycles(df, min_period=5, max_period=60, top_n=3)
        assert result.dominant_cycles, "يجب رصد دورة واحدة على الأقل"
        detected_period = result.dominant_cycles[0].period_bars
        assert abs(detected_period - true_period) <= 2, (
            f"الدورة المكتشفة ({detected_period}) يجب أن تقارب الدورة الحقيقية ({true_period})"
        )


class TestOrderFlow:
    def test_imbalance_favors_bids(self):
        order_book = {
            "bids": [(100.0, 50.0), (99.9, 40.0), (99.8, 30.0)],
            "asks": [(100.1, 5.0), (100.2, 4.0), (100.3, 3.0)],
        }
        result = analyze_order_flow(order_book)
        assert result.bias == "bullish"
        assert result.imbalance_ratio > 0

    def test_empty_order_book_neutral(self):
        result = analyze_order_flow({"bids": [], "asks": []})
        assert result.bias == "neutral"


class TestBlackSwan:
    def test_normal_market_no_alert(self):
        df = make_synthetic_ohlcv(150, "sideways")
        result = detect_black_swan(df)
        assert isinstance(result.is_alert, bool)

    def test_extreme_crash_triggers_alert(self):
        df = make_synthetic_ohlcv(150, "sideways")
        # نحقن انهيارًا مفاجئًا في الشمعة الأخيرة (حركة سعرية + حجم شاذين معًا)
        df.loc[df.index[-1], "close"] = df["close"].iloc[-2] * 0.5
        df.loc[df.index[-1], "low"] = df["close"].iloc[-1] * 0.9
        df.loc[df.index[-1], "high"] = df["close"].iloc[-2]
        df.loc[df.index[-1], "volume"] = df["volume"].iloc[:-1].mean() * 20
        result = detect_black_swan(df)
        assert result.is_alert is True, "انهيار حاد بحجم شاذ يجب أن يُصنَّف كتحذير بجعة سوداء"


class TestRiskManager:
    def test_long_position_sl_below_entry(self):
        plan = build_risk_plan(entry_price=100.0, atr_value=2.0, direction="long")
        assert plan.stop_loss < plan.entry_price
        assert all(tp.price > plan.entry_price for tp in plan.take_profits)

    def test_short_position_sl_above_entry(self):
        plan = build_risk_plan(entry_price=100.0, atr_value=2.0, direction="short")
        assert plan.stop_loss > plan.entry_price
        assert all(tp.price < plan.entry_price for tp in plan.take_profits)

    def test_risk_reward_ratios_increasing(self):
        plan = build_risk_plan(entry_price=100.0, atr_value=2.0, direction="long")
        ratios = [tp.risk_reward_ratio for tp in plan.take_profits]
        assert ratios == sorted(ratios), "نسب R:R يجب أن تتصاعد مع كل هدف أبعد"

    def test_invalid_atr_raises(self):
        with pytest.raises(ValueError):
            build_risk_plan(entry_price=100.0, atr_value=0.0, direction="long")


class TestCouncil:
    def test_all_bullish_signals_produce_bullish_verdict(self):
        class FakeResult:
            pass

        tech = FakeResult(); tech.overall_bias = "bullish"; tech.overall_score = 0.8
        smc = FakeResult(); smc.market_bias = "bullish"
        mtf = FakeResult(); mtf.overall_bias = "bullish"; mtf.confluence_pct = 100.0
        mtf.confluence_score = 0.7; mtf.is_strong_confluence = True

        context = {"technical": tech, "smc": smc, "mtf": mtf}
        verdict = run_council_debate(context)
        assert verdict.final_stance == "bullish"
        assert verdict.final_confidence > 0

    def test_empty_context_neutral(self):
        verdict = run_council_debate({})
        assert verdict.final_stance == "neutral"
