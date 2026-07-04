"""
engine.py
==========
المحرك المركزي (Analysis Engine): نقطة الدخول الوحيدة التي تجمع
كل موديولات التحليل الثمانية + القدرات التقنية (البجعة السوداء،
MTF Confluence، إدارة المخاطر، مجلس الخبراء) في تقرير واحد شامل
وتوصية نهائية قابلة للعرض في واجهة Streamlit.

الاستخدام:
    from crypto_analysis_system.engine import run_full_analysis
    report = run_full_analysis("BTC", timeframe="4h")
    print(report.council_verdict.summary())
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field

import pandas as pd

from crypto_analysis_system.agents.council import CouncilVerdict, run_council_debate
from crypto_analysis_system.analysis.cycles import CycleAnalysisResult, analyze_cycles
from crypto_analysis_system.analysis.elliott import ElliottWaveResult, analyze_elliott_wave
from crypto_analysis_system.analysis.harmonic import HarmonicAnalysisResult, analyze_harmonic_patterns
from crypto_analysis_system.analysis.intermarket import IntermarketAnalysisResult, analyze_intermarket
from crypto_analysis_system.analysis.onchain import OnChainAnalysisResult, analyze_onchain
from crypto_analysis_system.analysis.orderflow import OrderFlowResult, analyze_order_flow
from crypto_analysis_system.analysis.smc import SMCAnalysisResult, analyze_smc
from crypto_analysis_system.analysis.technical import TechnicalAnalysisResult, analyze_technical
from crypto_analysis_system.blackswan.detector import BlackSwanResult, detect_black_swan
from crypto_analysis_system.config import CANDLES_LIMIT, DEFAULT_TIMEFRAME, MTF_TIMEFRAMES
from crypto_analysis_system.data.market_data import CoinInfo, market_data_service
from crypto_analysis_system.mtf.confluence import MTFConfluenceResult, analyze_mtf_confluence
from crypto_analysis_system.risk.risk_manager import RiskManagementPlan, build_risk_plan

logger = logging.getLogger("crypto_analysis_system.engine")


@dataclass
class FullAnalysisReport:
    coin: CoinInfo
    timeframe: str
    ohlcv: pd.DataFrame

    technical: TechnicalAnalysisResult | None = None
    smc: SMCAnalysisResult | None = None
    elliott: ElliottWaveResult | None = None
    harmonic: HarmonicAnalysisResult | None = None
    cycles: CycleAnalysisResult | None = None
    onchain: OnChainAnalysisResult | None = None
    orderflow: OrderFlowResult | None = None
    intermarket: IntermarketAnalysisResult | None = None
    black_swan: BlackSwanResult | None = None
    mtf: MTFConfluenceResult | None = None
    risk_plan: RiskManagementPlan | None = None
    council_verdict: CouncilVerdict | None = None

    errors: dict[str, str] = field(default_factory=dict)

    def final_recommendation_text(self) -> str:
        if self.council_verdict is None:
            return "لم يتمكّن النظام من توليد توصية (بيانات غير كافية)."
        return self.council_verdict.summary()


def _safe_run(name: str, fn, errors: dict[str, str], *args, **kwargs):
    """يشغّل دالة تحليل ويمسك أي استثناء بدل إيقاف كامل التقرير - كل
    موديول مستقل، وفشل واحد (مثل بيانات غير كافية لموديول معيّن) لا يجب
    أن يمنع باقي التقرير من الاكتمال."""
    try:
        return fn(*args, **kwargs)
    except Exception as exc:  # نطاق واسع مقصود: نريد استمرارية التقرير الكامل
        logger.warning("فشل موديول %s: %s", name, exc)
        errors[name] = str(exc)
        return None


def run_full_analysis(
    symbol_or_query: str,
    timeframe: str = DEFAULT_TIMEFRAME,
    candles_limit: int = CANDLES_LIMIT,
    account_balance: float | None = None,
    include_mtf: bool = True,
    include_intermarket: bool = True,
) -> FullAnalysisReport:
    """يشغّل كل موديولات التحليل على عملة معيّنة ويعيد تقريرًا شاملاً.

    Args:
        symbol_or_query: رمز العملة أو اسمها (مثل "BTC" أو "بيتكوين").
        timeframe: الفريم الزمني الأساسي للتحليل التفصيلي.
        candles_limit: عدد الشموع المطلوب جلبها.
        account_balance: رأس المال (اختياري) لحساب حجم المركز المقترح.
        include_mtf: تشغيل التوافق متعدد الفريمات (يستدعي بيانات إضافية).
        include_intermarket: تشغيل الارتباط العالمي (يستدعي Yahoo Finance).
    """
    coin = market_data_service.resolve_symbol(symbol_or_query)
    if coin is None:
        raise ValueError(f"لم يتم العثور على عملة تطابق '{symbol_or_query}' في عالمية السوق.")
    if coin.binance_symbol is None:
        raise ValueError(
            f"العملة {coin.symbol} غير مُدرجة على Binance، لذا لا يمكن إجراء التحليل "
            "الفني/الرسم البياني الكامل. جرّب عملة أخرى من القائمة الرئيسية."
        )

    df = market_data_service.get_ohlcv(coin, timeframe, limit=candles_limit)
    errors: dict[str, str] = {}

    technical = _safe_run("technical", analyze_technical, errors, df)
    smc = _safe_run("smc", analyze_smc, errors, df)
    elliott = _safe_run("elliott", analyze_elliott_wave, errors, df)
    harmonic = _safe_run("harmonic", analyze_harmonic_patterns, errors, df)
    cycles = _safe_run("cycles", analyze_cycles, errors, df)
    onchain = _safe_run("onchain", analyze_onchain, errors, df, coin.symbol)

    order_book = _safe_run("order_book_fetch", market_data_service.binance.get_order_book, errors, coin.binance_symbol)
    orderflow = _safe_run("orderflow", analyze_order_flow, errors, order_book) if order_book else None

    intermarket = None
    if include_intermarket:
        daily_df = df if timeframe == "1d" else _safe_run(
            "daily_ohlcv_fetch", market_data_service.get_ohlcv, errors, coin, "1d", 120,
        )
        if daily_df is not None:
            intermarket = _safe_run("intermarket", analyze_intermarket, errors, daily_df)

    black_swan = _safe_run("black_swan", detect_black_swan, errors, df)

    mtf = None
    if include_mtf:
        ohlcv_by_tf: dict[str, pd.DataFrame] = {}
        for tf in MTF_TIMEFRAMES:
            tf_df = df if tf == timeframe else _safe_run(
                f"ohlcv_fetch_{tf}", market_data_service.get_ohlcv, errors, coin, tf, candles_limit,
            )
            if tf_df is not None:
                ohlcv_by_tf[tf] = tf_df
        mtf = _safe_run("mtf", analyze_mtf_confluence, errors, ohlcv_by_tf)

    risk_plan = None
    if technical is not None and len(technical.dataframe) > 0:
        last_close = float(technical.dataframe["close"].iloc[-1])
        last_atr = float(technical.dataframe["atr"].iloc[-1])
        direction = "long" if technical.overall_bias != "bearish" else "short"
        if last_atr > 0:
            risk_plan = _safe_run(
                "risk_plan", build_risk_plan, errors, last_close, last_atr, direction, account_balance,
            )

    context = {
        "technical": technical, "smc": smc, "onchain": onchain, "orderflow": orderflow,
        "mtf": mtf, "intermarket": intermarket, "black_swan": black_swan, "harmonic": harmonic,
    }
    council_verdict = _safe_run("council", run_council_debate, errors, context)

    return FullAnalysisReport(
        coin=coin, timeframe=timeframe, ohlcv=df,
        technical=technical, smc=smc, elliott=elliott, harmonic=harmonic, cycles=cycles,
        onchain=onchain, orderflow=orderflow, intermarket=intermarket, black_swan=black_swan,
        mtf=mtf, risk_plan=risk_plan, council_verdict=council_verdict, errors=errors,
    )
