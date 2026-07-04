# Crypto Analyzer Pro - نظام التحليل المتكامل للعملات الرقمية

نظام تحليل متكامل للعملات الرقمية يدمج بين أقوى مدارس التحليل المالي والتقنيات البرمجية المتقدمة لتقديم أدق التوقعات الممكنة.

## المميزات

### 12 محرك تحليل متكامل:

| المحرك | الوصف |
|--------|-------|
| التحليل الفني | RSI, MACD, Moving Averages, Bollinger Bands, Stochastic |
| SMC & Price Action | Order Blocks, FVG, Market Structure, BOS/CHoCH |
| موجات إليوت | كشف الموجات الدافعة والتصحيحية مع نسب فيبوناتشي |
| الأنماط التوافقية | Gartley, Bat, Butterfly, Crab, Shark, Cypher بدقة 0.1% |
| التحليل الزمني | دورات زمنية مهيمنة + FFT + فيبوناتشي زمني |
| On-Chain | تدفقات المنصات + الحيتان + توزيع المحتفظين |
| تدفق الأوامر | Volume Profile + Delta + Imbalances + Absorption |
| الارتباط العالمي | DXY + S&P 500 + Gold + VIX + Treasury Yields |
| كاشف البجعة السوداء | رصد الشذوذ في الحجم والتذبذب والسيولة |
| التوافق متعدد الفريمات | تأكيد الإشارة عبر 1h, 4h, 1d, 1w |
| مجلس الخبراء | مناظرة AI (صعودي vs هبوطي vs ماكرو) |
| إدارة المخاطر | ATR-based SL/TP + Position Sizing + R:R |

### القدرات التقنية:
- تحديث لحظي عبر Binance API
- رسوم بيانية احترافية (Candlestick + Volume)
- واجهة عربية سهلة الاستخدام
- Docker للنشر السريع

## التشغيل السريع

### الطريقة 1: Docker (موصى بها)

```bash
# نسخ ملف البيئة
cp backend/.env.example backend/.env

# تعديل مفاتيح API (اختياري - يعمل بدونها بنمط المحاكاة)
# nano backend/.env

# التشغيل
docker-compose up --build
```

ثم افتح: http://localhost:3000

### الطريقة 2: تشغيل يدوي

#### Backend:
```bash
cd backend
pip install -r requirements.txt
python app.py
```

#### Frontend:
```bash
cd frontend
npm install
npm run dev
```

## إعداد Binance API (اختياري)

1. اذهب إلى https://www.binance.com/en/my/settings/api-management
2. أنشئ مفتاح API جديد
3. انسخ المفتاح والسر
4. ضعهما في `backend/.env`

> ملاحظة: النظام يعمل بدون مفاتيح API باستخدام بيانات محاكاة واقعية

## API Endpoints

| Endpoint | الوصف |
|----------|-------|
| `GET /api/health` | فحص صحة الخدمة |
| `GET /api/symbols` | قائمة العملات المتاحة |
| `GET /api/ticker/{symbol}` | السعر الحالي |
| `GET /api/klines/{symbol}?interval=4h` | بيانات الشموع |
| `GET /api/analyze/{symbol}?interval=4h` | التحليل الكامل |
| `GET /api/quick-signal/{symbol}` | إشارة سريعة |
| `GET /api/orderbook/{symbol}` | دفتر الأوامر |

## هيكل المشروع

```
crypto-analyzer/
├── backend/
│   ├── app.py              # Flask API الرئيسي
│   ├── config.py           # الإعدادات
│   ├── requirements.txt    # المكتبات
│   ├── api/
│   │   └── binance_client.py  # عميل Binance
│   └── engines/
│       ├── technical.py    # التحليل الفني
│       ├── smc.py          # Smart Money Concepts
│       ├── elliott.py      # موجات إليوت
│       ├── harmonic.py     # الأنماط التوافقية
│       ├── time_cycles.py  # الدورات الزمنية
│       ├── onchain.py      # On-Chain
│       ├── orderflow.py    # تدفق الأوامر
│       ├── intermarket.py  # الارتباط العالمي
│       ├── black_swan.py   # كاشف البجعة السوداء
│       ├── mtf_confluence.py # التوافق متعدد الفريمات
│       ├── risk_manager.py # إدارة المخاطر
│       └── multi_agent.py  # مجلس الخبراء
├── frontend/
│   ├── src/
│   │   ├── App.jsx         # التطبيق الرئيسي
│   │   ├── components/     # مكونات الواجهة
│   │   └── utils/          # أدوات مساعدة
│   └── package.json
├── docker-compose.yml
└── README.md
```

## الاستخدام

1. **اختر العملة** من القائمة المنسدلة (مثل BTC/USDT)
2. **اختر الإطار الزمني** (1H, 4H, 1D, 1W)
3. **اضغط "تحليل شامل"** لتشغيل جميع المحركات
4. **راجع النتائج** في التبويبات المختلفة:
   - نظرة عامة: ملخص + إشارة نهائية + رسم بياني
   - التحليل الفني: مؤشرات كلاسيكية
   - SMC: هيكل السوق + Order Blocks
   - الموجات: Elliott Wave Analysis
   - التوافقي: Harmonic Patterns
   - On-Chain: تحليل على السلسلة
   - إدارة المخاطر: SL/TP + Position Size
   - مجلس الخبراء: نتائج المناظرة

## تحذير

هذا النظام أداة تحليلية ولا يمثل نصيحة مالية. تداول العملات الرقمية ينطوي على مخاطر عالية. استخدم دائماً إدارة مخاطر صارمة ولا تخاطر بأكثر مما يمكنك تحمل خسارته.

## الترخيص

MIT License
