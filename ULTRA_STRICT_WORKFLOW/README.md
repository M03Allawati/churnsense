# 🐟 سمكة عُمان — Oman Fish Platform

منصة رقمية تربط صيادي عُمان بالمشترين مباشرةً

---

## 🚀 تشغيل المشروع (خطوة بخطوة)

### 1. الشروط المطلوبة
- Docker Desktop مثبت وشغّال
- لا تحتاج Python أو Node.js على جهازك

### 2. انسخ المشروع
```bash
cp -r /path/to/oman-fish ~/oman-fish
cd ~/oman-fish
```

### 3. شغّل المشروع
```bash
docker compose up --build
```

انتظر حتى ترى:
```
oman_fish_backend | * Running on http://0.0.0.0:5000
```

### 4. افتح في المتصفح

| الخدمة | الرابط |
|--------|--------|
| 🌐 الموقع | http://localhost:3000 |
| 🔧 phpMyAdmin | http://localhost:8080 |
| 🔌 API | http://localhost:5000/api/health |

### 5. بيانات phpMyAdmin
- Server: db
- Username: fishuser  
- Password: fishpass123
- Database: oman_fish

---

## 🔐 حساب الأدمن الافتراضي
- الهاتف: `99000000`
- كلمة المرور: `admin123`

---

## 📡 API Endpoints

### Auth
```
POST /api/auth/register     تسجيل
POST /api/auth/login        دخول
GET  /api/auth/me           بياناتي
```

### Fish Listings
```
GET  /api/fish/             قائمة الأسماك (مع فلاتر)
POST /api/fish/             إضافة صيد
GET  /api/fish/my           صيدي (صياد)
GET  /api/fish/:id          تفاصيل
POST /api/fish/:id/harbor-confirm  تأكيد الوصول
```

### Orders
```
POST /api/orders/           طلب جديد
GET  /api/orders/my         طلباتي (مشتري)
GET  /api/orders/fisherman  طلبات الصياد
PUT  /api/orders/:id/status تحديث الحالة
```

### Locations
```
GET /api/locations/governorates
GET /api/locations/wilayats/:gov_id
GET /api/locations/fish-types
GET /api/locations/harbors
```

### Pricing
```
GET /api/pricing/today?governorate_id=1
GET /api/pricing/history/:fish_type_id
```

### Admin
```
GET /api/admin/stats
GET /api/admin/fishermen/pending
PUT /api/admin/fishermen/:id/verify
GET /api/admin/users
```

---

## 🏗️ هيكل المشروع

```
oman-fish/
├── docker-compose.yml
├── .env
├── database/
│   └── init.sql          ← قاعدة البيانات الكاملة
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── app.py            ← Flask + SocketIO
│   └── src/
│       ├── config/db.py
│       ├── middleware/auth_middleware.py
│       └── routes/
│           ├── auth.py
│           ├── fish.py
│           ├── orders.py
│           ├── locations.py
│           ├── pricing.py
│           ├── chat.py
│           └── admin.py
└── frontend/
    ├── index.html         ← SPA كاملة
    ├── nginx.conf
    ├── css/style.css
    └── js/
        ├── api.js
        └── main.js
```

---

## ⛔ إيقاف المشروع
```bash
docker compose down
```

## 🗑️ حذف البيانات كاملاً
```bash
docker compose down -v
```

## 🔄 إعادة البناء بعد تغيير الكود
```bash
docker compose up --build
```
