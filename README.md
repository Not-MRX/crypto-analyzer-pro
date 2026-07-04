# 📊 نظام التحليل المتكامل للعملات الرقمية

أداة تحليل شخصية (تعمل محليًا على جهازك) تدمج 8 مدارس تحليل مالي +
6 قدرات تقنية متقدمة في واجهة واحدة سهلة الاستخدام (Streamlit).

## المدارس التحليلية المدمجة
| # | المدرسة | الملف |
|---|---------|-------|
| 1 | التحليل الفني الكلاسيكي (RSI, MACD, EMA, Bollinger, ATR) | `analysis/technical.py` |
| 2 | SMC & Price Action (Order Blocks, FVG, BOS/CHoCH) | `analysis/smc.py` |
| 3 | موجات إليوت (Elliott Wave) | `analysis/elliott.py` |
| 4 | الأنماط التوافقية (Gartley, Bat, Butterfly, Crab) بدقة 0.1% | `analysis/harmonic.py` |
| 5 | التحليل الزمني/الدوري (FFT Cycles) | `analysis/cycles.py` |
| 6 | On-Chain (مصادر مجانية فقط) | `analysis/onchain.py` |
| 7 | تدفق الأوامر (Order Flow / Order Book Imbalance) | `analysis/orderflow.py` |
| 8 | الارتباط العالمي (DXY / الذهب / S&P500) | `analysis/intermarket.py` |

## القدرات التقنية
- **بيانات لحظية**: Binance REST + WebSocket (`data/binance_client.py`)
- **عالمية السوق (كل العملات)**: CoinMarketCap كمصدر أساسي، CoinGecko كاحتياطي (`data/market_data.py`)
- **كاشف البجعة السوداء**: `blackswan/detector.py`
- **توافق متعدد الفريمات (MTF)**: `mtf/confluence.py`
- **إدارة مخاطر ديناميكية (ATR-Based)**: `risk/risk_manager.py`
- **مجلس الخبراء (Multi-Agent Debate)**: `agents/council.py`
- **محرك الرسوم البيانية (Apex Pro Chart)**: `charting/apex_chart.py`

كل هذه القدرات تُجمَّع عبر `engine.py` (المحرك المركزي)، وتُعرض في `app.py` (واجهة Streamlit).

---

## ⚙️ التثبيت والتشغيل (على جهازك الشخصي)

> **ملاحظة مهمة**: تم بناء هذا الكود بالكامل داخل بيئة عمل لا تملك اتصالاً
> بالإنترنت (sandbox معزول)، لذلك لم يتم تشغيله فعليًا بعد. تم التحقق من
> صحة كل الصيغ الرياضية الحرجة (RSI, ATR, نسب الهارمونيك، MACD، FFT)
> يدويًا مقابل مراجع موثّقة، لكنك ستحتاج لتثبيت المتطلبات وتشغيله على
> جهازك لأول مرة كخطوة تحقق نهائية.

### 1. تثبيت المتطلبات
```bash
cd crypto_analysis_system
python3 -m venv .venv
source .venv/bin/activate   # على Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. ضبط مفاتيح API
```bash
cp .env.example .env
```
افتح `.env` وأضف:
- **`COINMARKETCAP_API_KEY`** (ضروري لعرض كل عملات السوق - آلاف العملات، وليس فقط أزواج Binance). احصل على مفتاح مجاني (Basic Plan) من: https://coinmarketcap.com/api/
- **`ETHERSCAN_API_KEY`** (اختياري - لتفعيل تتبع تحويلات الحيتان على Ethereum في تبويب On-Chain). مجاني من: https://etherscan.io/apis
- باقي المفاتيح اختيارية تمامًا.

> بدون مفتاح CoinMarketCap، تعمل الأداة بقائمة احتياطية محدودة (~15 عملة كبرى) عبر Binance مباشرة.

### 3. (اختياري) إضافة عناوين محافظ Etherscan لتتبع الحيتان
افتح `data/etherscan_client.py` وأضف عناوين محافظ تبادل حقيقية ومحدَّثة
في `KNOWN_EXCHANGE_WALLETS` (القيم الافتراضية فارغة عمدًا لأن هذه
العناوين تتغيّر بمرور الوقت ولا يمكن تضمين قائمة "مضمونة الصحة" تلقائيًا).

### 4. تشغيل الأداة
```bash
streamlit run app.py
```
ستفتح الأداة تلقائيًا في المتصفح على `http://localhost:8501`.

### 5. تشغيل الاختبارات (اختياري، للتأكد من سلامة الحسابات)
```bash
pip install pytest
pytest tests/ -v
```

---

## ⚠️ تنويهات مهمة
1. **On-Chain**: بناءً على طلبك، يستخدم هذا الموديول مصادر مجانية فقط
   (Etherscan Free + تقريب من بيانات Binance)، وليس بديلاً كامل الدقة
   عن مزودين متخصصين مدفوعين (Glassnode/Nansen/Whale Alert).
2. **الأنماط التوافقية (Harmonic)**: تُصنَّف كـ"مؤكدة" فقط عند تطابق
   نسب فيبوناتشي بدقة 0.1% (كما طلبت)، وهذا نادر عمليًا. الأنماط التي
   تطابق بسماحية أوسع (5%) تُصنَّف كـ"محتملة" ويُنصح بمعاملتها بحذر أكبر.
3. **الأداة ليست نصيحة استثمارية**: كل التحليلات هي أدوات مساعدة
   لدعم القرار، وليست ضمانًا لنتائج السوق المستقبلية.
4. **الفريمات المتعددة (MTF) والارتباط العالمي**: تستدعي بيانات إضافية
   من Binance/Yahoo Finance، وقد تزيد وقت التحميل قليلاً - يمكن تعطيلها
   من "إعدادات متقدمة" في الشريط الجانبي إن أردت تحليلاً أسرع.

## بنية المشروع
```
crypto_analysis_system/
├── app.py                  # واجهة Streamlit
├── engine.py                # المحرك المركزي
├── config.py                 # كل الإعدادات المركزية
├── data/                       # عملاء البيانات (Binance/CoinGecko/CMC/Etherscan/Yahoo)
├── analysis/                     # 8 موديولات التحليل
├── blackswan/                       # كاشف البجعة السوداء
├── mtf/                                # التوافق متعدد الفريمات
├── risk/                                  # إدارة المخاطر
├── agents/                                  # مجلس الخبراء
├── charting/                                   # محرك الرسوم البيانية
├── utils/                                        # HTTP + Cache
└── tests/                                          # اختبارات synthetic
```
