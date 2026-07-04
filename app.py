"""
app.py
========
واجهة Streamlit الاحترافية لنظام التحليل المتكامل للعملات الرقمية.

تصميم داكن (Dark Theme) بسيط ومباشر لتشغيل يومي شخصي:
- الشريط الجانبي: بحث/اختيار عملة من كل عملات السوق (CoinMarketCap)،
  اختيار الفريم الزمني، رأس المال (اختياري لحساب حجم المركز)، وزر تشغيل.
- الجسم الرئيسي: لوحة قرار مجلس الخبراء في الأعلى (أهم معلومة)،
  ثم تحذير البجعة السوداء إن وُجد، ثم الشارت الاحترافي، ثم تبويبات
  منفصلة لكل مدرسة تحليل (فني/SMC/إليوت/هارمونيك/دورات/ماكرو/On-Chain/Order Flow).

يعمل عبر: streamlit run app.py
"""
from __future__ import annotations

import streamlit as st

from crypto_analysis_system.config import MTF_TIMEFRAMES, TIMEFRAMES
from crypto_analysis_system.data.market_data import market_data_service
from crypto_analysis_system.engine import run_full_analysis

st.set_page_config(
    page_title="نظام التحليل المتكامل للعملات الرقمية",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# تنسيق CSS احترافي (Dark Theme)
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
    .main { background-color: #0e1117; }
    .stApp { background-color: #0e1117; }
    .metric-card {
        background: linear-gradient(145deg, #161b26, #1a2130);
        border: 1px solid #2a3142;
        border-radius: 12px;
        padding: 18px 20px;
        margin-bottom: 10px;
    }
    .bullish-badge { color: #26a69a; font-weight: 700; }
    .bearish-badge { color: #ef5350; font-weight: 700; }
    .neutral-badge { color: #b0b8c4; font-weight: 700; }
    .blackswan-alert {
        background: linear-gradient(90deg, #3a1414, #1a0d0d);
        border: 1px solid #ef5350;
        border-radius: 10px;
        padding: 14px 18px;
        color: #ffcdd2;
        font-weight: 600;
    }
    h1, h2, h3 { color: #e6e6e6; }
    </style>
    """,
    unsafe_allow_html=True,
)


def bias_badge(bias: str) -> str:
    mapping = {
        "bullish": "<span class='bullish-badge'>▲ صعودي</span>",
        "bearish": "<span class='bearish-badge'>▼ هبوطي</span>",
        "neutral": "<span class='neutral-badge'>● محايد</span>",
        "accumulation": "<span class='bullish-badge'>▲ تجميع</span>",
        "distribution": "<span class='bearish-badge'>▼ تصريف</span>",
        "supportive": "<span class='bullish-badge'>▲ داعمة</span>",
        "headwind": "<span class='bearish-badge'>▼ ضاغطة</span>",
    }
    return mapping.get(bias, bias)


# ---------------------------------------------------------------------------
# الشريط الجانبي: التحكم
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("## ⚙️ لوحة التحكم")
    cmc_configured = market_data_service.cmc.is_configured()
    if not cmc_configured:
        st.warning(
            "⚠️ مفتاح CoinMarketCap غير مضبوط. الأداة تعمل حاليًا بقائمة احتياطية "
            "محدودة من العملات. أضف COINMARKETCAP_API_KEY في ملف .env للحصول على "
            "كل عملات السوق (آلاف العملات).",
            icon="⚠️",
        )

    query = st.text_input("🔍 ابحث عن عملة (رمز أو اسم)", value="BTC", placeholder="مثال: BTC أو Bitcoin")

    matches = []
    if query:
        try:
            matches = market_data_service.search_coins(query, limit=20)
        except Exception as exc:
            st.error(f"تعذّر البحث عن العملات: {exc}")

    selected_symbol = None
    if matches:
        options = [f"{c.symbol} - {c.name}" + ("" if c.binance_symbol else " (غير متاح على Binance)") for c in matches]
        idx = st.selectbox("اختر العملة", options=range(len(options)), format_func=lambda i: options[i])
        selected_symbol = matches[idx].symbol
    elif query:
        st.info("لا توجد نتائج مطابقة. جرّب رمزًا آخر.")

    timeframe = st.selectbox("⏱️ الفريم الزمني الأساسي", options=TIMEFRAMES, index=TIMEFRAMES.index("4h"))

    with st.expander("⚙️ إعدادات متقدمة"):
        account_balance = st.number_input("رأس المال (لحساب حجم المركز المقترح، اختياري)", min_value=0.0, value=0.0, step=100.0)
        include_mtf = st.checkbox("تفعيل التوافق متعدد الفريمات (MTF)", value=True)
        include_intermarket = st.checkbox("تفعيل الارتباط العالمي (Intermarket)", value=True)

    run_button = st.button("🚀 تشغيل التحليل الكامل", type="primary", use_container_width=True)

    st.markdown("---")
    st.caption("مصادر البيانات: CoinMarketCap (عالمية السوق) · Binance (لحظي/OHLCV) · CoinGecko (احتياطي) · Yahoo Finance (ماكرو)")


# ---------------------------------------------------------------------------
# الجسم الرئيسي
# ---------------------------------------------------------------------------
st.markdown("# 📊 نظام التحليل المتكامل للعملات الرقمية")
st.caption("تحليل فني + SMC + إليوت + هارمونيك + دورات زمنية + On-Chain + Order Flow + ارتباط عالمي، مع مجلس خبراء وإدارة مخاطر ديناميكية.")

if not run_button:
    st.info("👈 اختر عملة والفريم الزمني من الشريط الجانبي، ثم اضغط 'تشغيل التحليل الكامل'.")
    st.stop()

if not selected_symbol:
    st.error("يرجى اختيار عملة صالحة أولاً.")
    st.stop()

with st.spinner(f"جاري تشغيل كل موديولات التحليل على {selected_symbol}..."):
    try:
        report = run_full_analysis(
            selected_symbol, timeframe=timeframe,
            account_balance=account_balance or None,
            include_mtf=include_mtf, include_intermarket=include_intermarket,
        )
    except Exception as exc:
        st.error(f"فشل تشغيل التحليل: {exc}")
        st.stop()

# --- تحذير البجعة السوداء (أولوية قصوى في العرض) ---
if report.black_swan and report.black_swan.is_alert:
    st.markdown(f"<div class='blackswan-alert'>⚠️ {report.black_swan.summary()}</div>", unsafe_allow_html=True)
    for w in report.black_swan.warnings:
        st.markdown(f"- **{w.trigger}** ({w.severity}): {w.detail}")
    st.markdown("---")

# --- قرار مجلس الخبراء ---
st.markdown("## 🏛️ قرار مجلس الخبراء (Multi-Agent Debate)")
if report.council_verdict:
    v = report.council_verdict
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(f"<div class='metric-card'><b>الموقف النهائي</b><br>{bias_badge(v.final_stance)}</div>", unsafe_allow_html=True)
    with col2:
        st.markdown(f"<div class='metric-card'><b>مستوى الثقة</b><br>{v.final_confidence:.0%}</div>", unsafe_allow_html=True)
    with col3:
        st.markdown(f"<div class='metric-card'><b>مستوى التوافق بين الوكلاء</b><br>{v.consensus_level}</div>", unsafe_allow_html=True)

    with st.expander("🗣️ عرض مناظرة الوكلاء بالتفصيل"):
        for op in v.opinions:
            st.markdown(f"**{op.agent_name}** — {bias_badge(op.stance)} (ثقة {op.confidence:.0%})")
            st.caption(op.argument)
else:
    st.warning("تعذّر توليد قرار مجلس الخبراء (بيانات غير كافية).")

st.markdown("---")

# --- الشارت الاحترافي ---
st.markdown("## 📈 Apex Pro Chart")
try:
    from crypto_analysis_system.charting.apex_chart import build_apex_pro_chart
    fig = build_apex_pro_chart(
        report.ohlcv, symbol=report.coin.symbol, timeframe=report.timeframe,
        smc_result=report.smc, harmonic_result=report.harmonic, risk_plan=report.risk_plan,
    )
    st.plotly_chart(fig, use_container_width=True)
except Exception as exc:
    st.error(f"تعذّر رسم الشارت: {exc}")

st.markdown("---")

# --- خطة إدارة المخاطر ---
if report.risk_plan:
    st.markdown("## 🛡️ خطة إدارة المخاطر (ATR-Based)")
    rp = report.risk_plan
    cols = st.columns(2 + len(rp.take_profits))
    cols[0].metric("سعر الدخول", f"{rp.entry_price:.4f}")
    cols[1].metric("وقف الخسارة", f"{rp.stop_loss:.4f}")
    for i, tp in enumerate(rp.take_profits):
        cols[2 + i].metric(f"TP{tp.level}", f"{tp.price:.4f}", delta=f"R:R {tp.risk_reward_ratio:.1f}")
    if rp.suggested_position_size:
        st.caption(f"حجم المركز المقترح: {rp.suggested_position_size:.4f} وحدة (بناءً على مخاطرة {rp.risk_amount:.2f} من رأس المال المدخل)")
    st.markdown("---")

# --- تبويبات مدارس التحليل ---
tabs = st.tabs([
    "📐 فني كلاسيكي", "🏦 SMC & Price Action", "🌊 إليوت", "🔷 هارمونيك",
    "⏳ دورات زمنية", "🐋 On-Chain", "📊 Order Flow", "🌍 ارتباط عالمي", "🕐 MTF Confluence",
])

with tabs[0]:
    if report.technical:
        st.markdown(f"### {bias_badge(report.technical.overall_bias)} (قوة {report.technical.overall_score:+.2f})")
        for s in report.technical.signals:
            st.markdown(f"- **{s.indicator}**: {bias_badge(s.signal)} — {s.detail}")
    else:
        st.info(report.errors.get("technical", "لا توجد بيانات كافية."))

with tabs[1]:
    if report.smc:
        st.markdown(f"### {report.smc.summary()}")
        st.markdown(f"**{len(report.smc.order_blocks)}** منطقة Order Block و **{len(report.smc.fvgs)}** فجوة FVG غير معبأة.")
        if report.smc.structure_events:
            last_events = report.smc.structure_events[-5:]
            st.markdown("**آخر أحداث هيكل السوق:**")
            for ts, ev in last_events:
                st.markdown(f"- {ts}: `{ev.value}`")
    else:
        st.info(report.errors.get("smc", "لا توجد بيانات كافية."))

with tabs[2]:
    if report.elliott:
        st.markdown(f"### {report.elliott.summary()}")
        if report.elliott.wave_count:
            st.markdown("**نقاط العدّ الموجي المكتشفة:**")
            for wp in report.elliott.wave_count:
                st.markdown(f"- الموجة {wp.label.value}: {wp.price:.4f} عند {wp.index}")
    else:
        st.info(report.errors.get("elliott", "لا توجد بيانات كافية."))

with tabs[3]:
    if report.harmonic:
        st.markdown(f"### {report.harmonic.summary()}")
        for p in report.harmonic.patterns:
            st.markdown(f"- {p.summary()}")
    else:
        st.info(report.errors.get("harmonic", "لا توجد بيانات كافية."))

with tabs[4]:
    if report.cycles:
        st.markdown(f"### {report.cycles.summary()}")
        for c in report.cycles.dominant_cycles:
            st.markdown(
                f"- دورة ≈ **{c.period_bars}** شمعة (قوة {c.strength:.0%}) - "
                f"القاع القادم بعد ~{c.estimated_next_trough_in_bars} شمعة، القمة القادمة بعد ~{c.estimated_next_peak_in_bars} شمعة."
            )
    else:
        st.info(report.errors.get("cycles", "لا توجد بيانات كافية."))

with tabs[5]:
    if report.onchain:
        st.markdown(f"### {bias_badge(report.onchain.overall_bias)}")
        st.caption(report.onchain.data_quality_note)
        for s in report.onchain.signals:
            st.markdown(f"- **{s.source}** ({s.confidence}): {bias_badge(s.bias)} — {s.detail}")
    else:
        st.info(report.errors.get("onchain", "لا توجد بيانات كافية."))

with tabs[6]:
    if report.orderflow:
        st.markdown(f"### {report.orderflow.summary()}")
        st.markdown(f"حجم الشراء: {report.orderflow.total_bid_volume:.2f} | حجم البيع: {report.orderflow.total_ask_volume:.2f}")
        if report.orderflow.liquidity_walls:
            st.markdown("**جدران السيولة المرصودة:**")
            for w in report.orderflow.liquidity_walls:
                st.markdown(f"- {w.side.upper()} عند {w.price:.4f} بكمية {w.quantity:.2f}")
    else:
        st.info(report.errors.get("orderflow", "لا توجد بيانات كافية (تحقق من الاتصال بـ Binance)."))

with tabs[7]:
    if report.intermarket and report.intermarket.correlations:
        st.markdown(f"### {report.intermarket.summary()}")
        for c in report.intermarket.correlations:
            st.markdown(f"- {c.interpretation}")
    else:
        st.info(report.errors.get("intermarket", "لا توجد بيانات كافية (تحقق من yfinance/الاتصال بالإنترنت)."))

with tabs[8]:
    if report.mtf and report.mtf.timeframe_biases:
        st.markdown(f"### {report.mtf.summary()}")
        for b in report.mtf.timeframe_biases:
            st.markdown(f"- **{b.timeframe}**: {bias_badge(b.bias)} (قوة {b.score:+.2f})")
    else:
        st.info(report.errors.get("mtf", "لا توجد بيانات كافية أو الميزة غير مفعّلة."))

st.markdown("---")
st.caption("⚠️ هذا النظام أداة تحليلية مساعدة وليس نصيحة استثمارية. اتخذ قراراتك بمسؤوليتك الكاملة وبعد بحث مستقل.")
