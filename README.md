# نبضة (Nabdha AI)

**أول منصة تنبيهات استثمارية فائقة السرعة في العراق والمنطقة**

ت تعمل على مدار الساعة، تلتقط الفرص السعرية اللحظية من مئات الأسواق والصفحات التجارية، وتطلق إشعاراً فورياً على هاتف المستثمر قبل أن يراه أحد.

## المكونات

- **Nabdha API** - FastAPI backend
- **Collector Engine** - Facebook & Telegram scrapers
- **Analyzer** - Mimo v2.5 Flash integration
- **Alert Generator** - WhatsApp & push notifications
- **Frontend** - Landing page

## التشغيل السريع

```bash
# 1. استنساخ المستودع
git clone https://github.com/YOUR_USERNAME/nabdha.git
cd nabdha

# 2. تثبيت المتطلبات
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt

# 3. إعداد ملف .env
copy .env.example .env
# عدّل المفاتيح في .env

# 4. تشغيل Docker
docker-compose up -d

# 5. تشغيل API
uvicorn app.api.app:app --reload

# 6. تشغيل Worker
python main.py
```

## البنية

```
nabdha/
├── app/
│   ├── core/           # الإعدادات وقاعدة البيانات
│   ├── models/         # نماذج SQLAlchemy
│   ├── collectors/     # جامعات البيانات (Facebook, Telegram)
│   ├── analyzer/       # محلل Mimo AI
│   ├── alerts/         # مولّد التنبيهات
│   └── api/            # FastAPI routes
├── frontend/           # صفحة الهبوط
├── scripts/            # سكريبتات SQL
├── main.py             # عامل الجدولة الرئيسي
└── docker-compose.yml
```

## التكلفة الشهرية المتوقعة

| البند | التكلفة |
|-------|---------|
| VPS | $20 |
| قاعدة بيانات | $15 |
| Redis | $10 |
| Mimo API (100K/day) | ~$5 |
| WhatsApp (500 مستخدم) | ~$75 |
| **الإجمالي** | **~$120** |

14 مشتركاً بـ $9/شهر يغطون التكلفة.
