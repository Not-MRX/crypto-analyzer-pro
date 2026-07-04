"""
agents/council.py
====================
مجلس الخبراء (Multi-Agent Debate): محاكاة مناظرة بين 4 وكلاء
متخصصين، كل منهم يقرأ نفس التحليلات المُجمَّعة من كل الموديولات
لكن من زاوية مختلفة، ثم "يتناظرون" (يعرض كل وكيل حجته) وتُحسب
نتيجة نهائية مرجّحة بالأوزان المحددة في config.AGENT_WEIGHTS.

هذه النسخة تعمل بمنطق قواعد (Rule-Based) بالكامل - كل وكيل يحلل
البيانات الفعلية المُدخلة إليه (وليس نصًا عشوائيًا)، مما يجعل
"المناظرة" شفافة وقابلة للتفسير الكامل (Explainable)، بدون الحاجة
لأي مفتاح LLM خارجي أو تكلفة إضافية.

إن رغب المستخدم مستقبلاً بمناظرة نصية أكثر ذكاءً (توليد حجج طبيعية)،
يمكن استبدال دالة `_agent_statement` بنداء LLM حقيقي دون تغيير بنية
النظام (نفس المدخلات/المخرجات).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from crypto_analysis_system.config import AGENT_WEIGHTS


@dataclass
class AgentOpinion:
    agent_name: str
    stance: str        # "bullish" | "bearish" | "neutral"
    confidence: float   # 0.0 - 1.0
    argument: str        # الحجة النصية المفسّرة لموقف الوكيل


@dataclass
class CouncilVerdict:
    opinions: list[AgentOpinion] = field(default_factory=list)
    final_stance: str = "neutral"      # "bullish" | "bearish" | "neutral"
    final_confidence: float = 0.0       # 0.0 - 1.0
    weighted_score: float = 0.0          # -1.0 .. +1.0
    consensus_level: str = "low"          # "low" | "medium" | "high"

    def summary(self) -> str:
        labels = {"bullish": "شراء", "bearish": "بيع", "neutral": "انتظار/محايد"}
        return (
            f"قرار مجلس الخبراء: {labels[self.final_stance]} "
            f"(ثقة {self.final_confidence:.0%}, توافق {self.consensus_level})"
        )


def _bullish_agent(context: dict[str, Any]) -> AgentOpinion:
    """الوكيل الصعودي: يبحث عن كل الأسباب المنطقية للشراء في البيانات،
    ويعطي وزنًا أكبر لإشارات الزخم الإيجابي والتجميع."""
    reasons: list[str] = []
    score = 0.0

    tech = context.get("technical")
    if tech and tech.overall_bias == "bullish":
        reasons.append(f"التحليل الفني صعودي (قوة {tech.overall_score:+.2f})")
        score += tech.overall_score

    smc = context.get("smc")
    if smc and smc.market_bias == "bullish":
        reasons.append("هيكل السوق (SMC) يُظهر استمرارًا/تغيّر طابع صعودي")
        score += 0.3

    onchain = context.get("onchain")
    if onchain and onchain.overall_bias == "accumulation":
        reasons.append("إشارات On-Chain تشير إلى تجميع")
        score += 0.2

    orderflow = context.get("orderflow")
    if orderflow and orderflow.bias == "bullish":
        reasons.append("اختلال دفتر الأوامر لصالح المشترين")
        score += 0.2

    mtf = context.get("mtf")
    if mtf and mtf.overall_bias == "bullish":
        reasons.append(f"توافق متعدد الفريمات صعودي ({mtf.confluence_pct:.0f}%)")
        score += mtf.confluence_score

    confidence = min(max(score, 0.0), 1.0)
    argument = "؛ ".join(reasons) if reasons else "لا توجد أدلة صعودية كافية في البيانات الحالية."
    stance = "bullish" if confidence > 0.2 else "neutral"
    return AgentOpinion("الوكيل الصعودي (Bullish Agent)", stance, round(confidence, 2), argument)


def _bearish_agent(context: dict[str, Any]) -> AgentOpinion:
    """الوكيل الهبوطي: يبحث عن كل مخاطر الانعكاس/الضعف في البيانات."""
    reasons: list[str] = []
    score = 0.0

    tech = context.get("technical")
    if tech and tech.overall_bias == "bearish":
        reasons.append(f"التحليل الفني هبوطي (قوة {tech.overall_score:+.2f})")
        score += abs(tech.overall_score)

    smc = context.get("smc")
    if smc and smc.market_bias == "bearish":
        reasons.append("هيكل السوق (SMC) يُظهر استمرارًا/تغيّر طابع هبوطي")
        score += 0.3

    onchain = context.get("onchain")
    if onchain and onchain.overall_bias == "distribution":
        reasons.append("إشارات On-Chain تشير إلى تصريف")
        score += 0.2

    orderflow = context.get("orderflow")
    if orderflow and orderflow.bias == "bearish":
        reasons.append("اختلال دفتر الأوامر لصالح البائعين")
        score += 0.2

    mtf = context.get("mtf")
    if mtf and mtf.overall_bias == "bearish":
        reasons.append(f"توافق متعدد الفريمات هبوطي ({mtf.confluence_pct:.0f}%)")
        score += abs(mtf.confluence_score)

    confidence = min(max(score, 0.0), 1.0)
    argument = "؛ ".join(reasons) if reasons else "لا توجد أدلة هبوطية كافية في البيانات الحالية."
    stance = "bearish" if confidence > 0.2 else "neutral"
    return AgentOpinion("الوكيل الهبوطي (Bearish Agent)", stance, round(confidence, 2), argument)


def _macro_agent(context: dict[str, Any]) -> AgentOpinion:
    """الوكيل الماكرو: يركّز فقط على السياق الأشمل (الارتباط العالمي +
    كاشف البجعة السوداء) بصرف النظر عن تفاصيل الشارت اللحظية."""
    reasons: list[str] = []
    score = 0.0

    intermarket = context.get("intermarket")
    if intermarket:
        if intermarket.macro_bias == "supportive":
            reasons.append("البيئة الكلية (DXY/الذهب/S&P500) داعمة نسبيًا")
            score += 0.4
        elif intermarket.macro_bias == "headwind":
            reasons.append("البيئة الكلية ضاغطة نسبيًا (دولار قوي/ضعف الأسهم)")
            score -= 0.4

    black_swan = context.get("black_swan")
    if black_swan and black_swan.is_alert:
        reasons.append("⚠️ كاشف البجعة السوداء نشط - يوصي الوكيل بالحذر الشديد بصرف النظر عن الاتجاه")
        score = -abs(score) - 0.3  # البجعة السوداء تدفع الوكيل الماكرو نحو التحذير بقوة

    confidence = min(abs(score), 1.0)
    stance = "bullish" if score > 0.2 else "bearish" if score < -0.2 else "neutral"
    argument = "؛ ".join(reasons) if reasons else "لا توجد مخاطر أو دعم كلي واضح حاليًا."
    return AgentOpinion("الوكيل الماكرو (Macro Agent)", stance, round(confidence, 2), argument)


def _risk_agent(context: dict[str, Any]) -> AgentOpinion:
    """وكيل المخاطر: لا يصوّت على الاتجاه، بل يقيّم "جودة" فرصة الدخول
    (نسبة مخاطرة/عائد، وضوح الهيكل) - يميل لتخفيف الحماس في الحالات الغامضة."""
    reasons: list[str] = []
    score = 0.0

    mtf = context.get("mtf")
    if mtf and not mtf.is_strong_confluence:
        reasons.append("عدم اتفاق كامل بين الفريمات - يوصي الوكيل بالحذر وتقليل حجم المركز")
        score -= 0.2

    black_swan = context.get("black_swan")
    if black_swan and black_swan.is_alert:
        reasons.append("ظروف سوق شاذة حاليًا - يوصي الوكيل بتجنّب الدخول الجديد مؤقتًا")
        score -= 0.5

    harmonic = context.get("harmonic")
    if harmonic and harmonic.patterns:
        best = max(harmonic.patterns, key=lambda p: p.match_precision)
        if best.is_confirmed:
            reasons.append(f"نمط {best.name} مؤكد بدقة عالية يدعم نقطة دخول واضحة")
            score += 0.3 if best.bias == "bullish" else -0.3

    confidence = min(abs(score), 1.0)
    stance = "bullish" if score > 0.15 else "bearish" if score < -0.15 else "neutral"
    argument = "؛ ".join(reasons) if reasons else "لا توجد مخاوف أو دعم إضافي من زاوية إدارة المخاطر."
    return AgentOpinion("وكيل المخاطر (Risk Agent)", stance, round(confidence, 2), argument)


AGENTS = {
    "bullish_agent": _bullish_agent,
    "bearish_agent": _bearish_agent,
    "macro_agent": _macro_agent,
    "risk_agent": _risk_agent,
}


def run_council_debate(context: dict[str, Any]) -> CouncilVerdict:
    """يشغّل كل الوكلاء على نفس السياق (نتائج كل موديولات التحليل)
    ويجمع آراءهم في قرار نهائي مرجّح بالأوزان المحددة مسبقًا.

    Args:
        context: dict يحوي نتائج الموديولات بالمفاتيح المتوقعة:
            "technical", "smc", "onchain", "orderflow", "mtf",
            "intermarket", "black_swan", "harmonic" (أي مفتاح غائب
            يُعامل بأمان كـ None داخل كل وكيل).
    """
    # نربط كل وكيل برأيه عبر مفتاحه الصريح (وليس بترتيب القوائم) لتجنّب
    # أي خطأ صامت إذا تغيّر ترتيب AGENTS أو AGENT_WEIGHTS مستقبلاً.
    opinions_by_key = {agent_key: agent_fn(context) for agent_key, agent_fn in AGENTS.items()}
    opinions = list(opinions_by_key.values())

    stance_to_score = {"bullish": 1.0, "bearish": -1.0, "neutral": 0.0}
    weighted_sum = 0.0
    total_weight = 0.0
    for agent_key, opinion in opinions_by_key.items():
        weight = AGENT_WEIGHTS.get(agent_key, 1.0)
        directional_value = stance_to_score[opinion.stance] * opinion.confidence
        weighted_sum += directional_value * weight
        total_weight += weight

    weighted_score = weighted_sum / total_weight if total_weight > 0 else 0.0

    final_stance = "neutral"
    if weighted_score > 0.15:
        final_stance = "bullish"
    elif weighted_score < -0.15:
        final_stance = "bearish"

    final_confidence = min(abs(weighted_score), 1.0)

    agreeing_agents = sum(1 for op in opinions if op.stance == final_stance and final_stance != "neutral")
    if final_stance == "neutral":
        consensus_level = "low"
    elif agreeing_agents >= 3:
        consensus_level = "high"
    elif agreeing_agents == 2:
        consensus_level = "medium"
    else:
        consensus_level = "low"

    return CouncilVerdict(
        opinions=opinions, final_stance=final_stance, final_confidence=round(final_confidence, 2),
        weighted_score=round(weighted_score, 3), consensus_level=consensus_level,
    )
