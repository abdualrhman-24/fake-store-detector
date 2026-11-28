"""
main.py
مسار الملف: backend/main.py
================================================
مهمة هذا الملف:
السيرفر الرئيسي - يستقبل طلبات من Flutter
ويرجع نتيجة التحليل

لتشغيله:
    python main.py
    أو
    uvicorn main:app --reload
================================================
"""

import joblib
import numpy as np
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, HttpUrl
from feature_extractor import extract_features

# ===================================================
# إعداد التطبيق
# ===================================================

# FastAPI: إطار عمل سريع لبناء APIs في Python
# نقدر نوصف كل endpoint بوضوح
app = FastAPI(
    title="Fake Store Detector API",
    description="يحلل المتاجر الإلكترونية ويكتشف المزيفة منها",
    version="1.0.0"
)

# CORS: يسمح لـ Flutter بالتواصل مع السيرفر
# بدونه، Flutter يرفض الطلبات من domain مختلف
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],        # نسمح لأي domain
    allow_methods=["*"],        # نسمح لكل أنواع الطلبات
    allow_headers=["*"],        # نسمح لكل الـ headers
)

# ===================================================
# تحميل الموديل عند تشغيل السيرفر
# ===================================================

# نحمّل الموديل مرة وحدة في البداية
# لو حمّلناه في كل طلب، السيرفر راح يكون بطيء
MODEL_PATH = 'model.pkl'

try:
    print(f"⏳ تحميل الموديل من {MODEL_PATH}...")
    model_data = joblib.load(MODEL_PATH)

    # نستخرج المكونات من القاموس اللي حفظناه في train.py
    model = model_data['model']
    scaler = model_data['scaler']
    feature_names = model_data['feature_names']

    print("✅ تم تحميل الموديل بنجاح!")

except FileNotFoundError:
    # لو ما في موديل، نعطي رسالة واضحة
    print("❌ ما لقينا model.pkl - شغّل train.py أولاً!")
    model = None
    scaler = None
    feature_names = []

# الموديل الاحتياطي: يعتمد على معلومات الدومين والأمان فقط
# نستخدمه لما الموقع يحجب فحص الصفحة (Cloudflare مثلاً)
DOMAIN_MODEL_PATH = 'model_domain.pkl'
try:
    domain_model_data = joblib.load(DOMAIN_MODEL_PATH)
    print("✅ تم تحميل الموديل الاحتياطي!")
except FileNotFoundError:
    print("⚠️ ما لقينا model_domain.pkl - المواقع المحجوبة بتطلع 'تعذّر التحليل'")
    domain_model_data = None


# ===================================================
# نماذج البيانات (Pydantic Models)
# ===================================================

class AnalyzeRequest(BaseModel):
    """
    نموذج الطلب - هيكل البيانات اللي نستقبلها من Flutter

    Pydantic يتحقق تلقائياً من صحة البيانات
    لو Flutter أرسل بيانات غلط، يرجع خطأ 422 تلقائياً
    """
    # HttpUrl: يتحقق إن القيمة URL صحيح
    url: str


class AnalyzeResponse(BaseModel):
    """
    نموذج الاستجابة - هيكل البيانات اللي نرسلها لـ Flutter
    """
    is_fake: bool           # هل مزيف؟
    trust_score: float      # درجة الثقة (0-100)
    verdict: str            # "Fake" أو "Legitimate"
    confidence: float       # مستوى ثقة الموديل (0-1)
    features: dict          # تفاصيل المزايا المستخرجة


# ===================================================
# Endpoints (نقاط النهاية)
# ===================================================

@app.get("/api")
def root():
    """
    الـ endpoint الرئيسي - للتحقق إن السيرفر يشتغل
    افتح المتصفح على http://localhost:8000/api تشوفه
    (الصفحة الرئيسية "/" صارت تعرض واجهة الموقع نفسها)
    """
    return {
        "message": "Fake Store Detector API يشتغل ✅",
        "version": "1.0.0",
        "endpoints": {
            "analyze": "/analyze",
            "health": "/health",
            "docs": "/docs"  # Swagger UI تلقائي من FastAPI
        }
    }


@app.get("/health")
def health_check():
    """
    يتحقق من حالة السيرفر والموديل
    Flutter يستخدمه للتأكد إن كل شيء شغّال
    """
    return {
        "status": "healthy" if model else "model_not_loaded",
        "model_loaded": model is not None,
        "features_count": len(feature_names)
    }


@app.post("/analyze", response_model=AnalyzeResponse)
async def analyze_store(request: AnalyzeRequest):
    """
    الـ endpoint الرئيسي - يستقبل URL ويرجع نتيجة التحليل

    POST /analyze
    Body: {"url": "https://example.com"}

    async: يعني هذه الدالة تعمل بشكل غير متزامن
    يسمح للسيرفر يستقبل طلبات أخرى بينما ينتظر الموقع يرد
    """

    # نتحقق إن الموديل محمّل
    if model is None:
        raise HTTPException(
            status_code=503,
            detail="الموديل غير محمّل. شغّل train.py أولاً."
        )

    url = request.url
    print(f"\n🔍 تحليل: {url}")

    try:
        # ===== الخطوة 1: استخراج المزايا =====
        print("⏳ استخراج المزايا...")
        raw_features = extract_features(url)
        print(f"✅ تم استخراج {len(raw_features)} مزية")

        # ===== الخطوة 2: تجهيز المزايا للموديل =====
        # نرتب المزايا بنفس ترتيب التدريب
        # لو مزية ما موجودة، نحطها صفر
        import pandas as pd

        feature_vector = {}
        for name in feature_names:
            value = raw_features.get(name, 0)
            # نضمن إن القيمة رقم - بعض المزايا ترجع datetime أو list
            try:
                feature_vector[name] = float(value)
            except (TypeError, ValueError):
                feature_vector[name] = 0.0

        # نحوّل لـ DataFrame بنفس أسماء الأعمدة اللي تدرّب عليها الـ scaler
        # هذا يحل تحذير "X does not have valid feature names"
        X = pd.DataFrame([feature_vector], columns=feature_names)

        # ===== الخطوة 3: تطبيع البيانات =====
        # نفس الـ scaler اللي استخدمناه في التدريب
        X_scaled = scaler.transform(X)

        # ===== الخطوة 4: التنبؤ =====
        # predict: يعطي التصنيف (0=شرعي، 1=مزيف)
        # int(): مهم! لأن البيانات التجريبية تعطي labels كـ float (0.0, 1.0)
        # بدون int()، probabilities[0.0] ينكسر
        prediction = int(model.predict(X_scaled)[0])

        # predict_proba: يعطي احتمال كل تصنيف
        # [0][0] = احتمال الشرعي، [0][1] = احتمال المزيف
        probabilities = model.predict_proba(X_scaled)[0]
        confidence = float(probabilities[prediction])

        # ===== الخطوة 5: حساب Trust Score =====
        # احتمال أن يكون شرعياً × 100
        trust_score = float(probabilities[0]) * 100

        is_fake = bool(prediction == 1)
        verdict = "Fake" if is_fake else "Legitimate"

        print(f"✅ النتيجة: {verdict} (Trust Score: {trust_score:.1f})")

        # ===== نحضّر التفاصيل للعرض في Flutter =====
        # نختار المزايا المهمة فقط (مو كلها)
        display_features = {
            'has_ssl': bool(raw_features.get('ssl_valid', 0)),
            'has_https': bool(raw_features.get('has_https', 0)),
            'domain_age_days': int(raw_features.get('domain_age_days', 0)),
            'domain_age_known': bool(raw_features.get('domain_age_known', 0)),
            'has_contact': bool(raw_features.get('has_contact_page', 0)),
            'has_about': bool(raw_features.get('has_about_page', 0)),
            'has_privacy': bool(raw_features.get('has_privacy_policy', 0)),
            'scam_words': int(raw_features.get('scam_word_count', 0)),
            'urgency_words': int(raw_features.get('urgency_word_count', 0)),
            'page_blocked': bool(raw_features.get('page_blocked', 0)),
        }

        # لو الموقع حجب الفحص الآلي (Cloudflare مثلاً)، تحليل المحتوى ما يعتمد عليه
        # فنستخدم الموديل الاحتياطي اللي يعتمد على الدومين والأمان بس
        if display_features['page_blocked']:
            if domain_model_data is not None:
                d_names = domain_model_data['feature_names']
                X_d = pd.DataFrame(
                    [{n: float(raw_features.get(n, 0) or 0) for n in d_names}],
                    columns=d_names,
                )
                X_d_scaled = domain_model_data['scaler'].transform(X_d)
                d_probs = domain_model_data['model'].predict_proba(X_d_scaled)[0]
                prediction = int(domain_model_data['model'].predict(X_d_scaled)[0])
                confidence = float(d_probs[prediction])
                trust_score = float(d_probs[0]) * 100
                is_fake = bool(prediction == 1)
                verdict = "Fake" if is_fake else "Legitimate"
                print(f"🛡️ الصفحة محجوبة - استخدمنا الموديل الاحتياطي: {verdict} ({trust_score:.1f})")
            else:
                # ما فيه موديل احتياطي: نرجع نتيجة "غير مؤكدة" (50 = المنطقة الصفراء)
                print("⚠️ الموقع حجب الفحص الآلي - النتيجة غير مؤكدة")
                trust_score = 50.0
                is_fake = False
                verdict = "Unverified"

        return AnalyzeResponse(
            is_fake=is_fake,
            trust_score=round(trust_score, 1),
            verdict=verdict,
            confidence=round(confidence, 3),
            features=display_features
        )

    except Exception as e:
        print(f"❌ خطأ في التحليل: {e}")
        # HTTPException: يرجع خطأ HTTP مع رسالة واضحة
        raise HTTPException(
            status_code=500,
            detail=f"خطأ في تحليل الموقع: {str(e)}"
        )


# ===================================================
# عرض واجهة الموقع (نسخة الويب من تطبيق Flutter)
# ===================================================
# مجلد web فيه ناتج الأمر: flutter build web
# كذا السيرفر نفسه يعرض الواجهة على "/" ويحلل على "/analyze"
# فيصير الموقع كله رابط واحد
# مهم: هذا يكون آخر شي، بعد كل الـ endpoints، عشان ما يغطي عليها
import os
from fastapi.staticfiles import StaticFiles

WEB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'web')
if os.path.isdir(WEB_DIR):
    app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")


# ===================================================
# تشغيل السيرفر
# ===================================================

if __name__ == '__main__':
    print("🚀 تشغيل السيرفر...")
    print("📍 العنوان: http://localhost:8000")
    print("📚 التوثيق: http://localhost:8000/docs")

    # uvicorn: السيرفر اللي يشغّل تطبيق FastAPI
    uvicorn.run(
        "main:app",         # اسم الملف:اسم التطبيق
        host="0.0.0.0",    # يقبل اتصالات من أي جهاز في الشبكة
        port=8000,          # رقم الـ Port
        reload=True         # يعيد التشغيل تلقائياً عند تعديل الكود
    )