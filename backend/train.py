"""
train.py
مسار الملف: backend/train.py
================================================
مهمة هذا الملف:
يدرّب موديل Random Forest على Dataset من Kaggle
ويحفظه كملف model.pkl

شغّله مرة وحدة بس:
    python train.py

بعد ما يخلص، ينشئ ملف model.pkl
هذا الملف هو الموديل الجاهز للاستخدام
================================================
"""

import pandas as pd
import numpy as np
import joblib
import os
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import classification_report, accuracy_score


# ===================================================
# إعدادات التدريب
# ===================================================

# مسار ملف البيانات - حمّله من Kaggle وحطه هنا
# Dataset مقترح: "Web Page Phishing Detection Dataset"
# رابطه: https://www.kaggle.com/datasets/shashwatwork/web-page-phishing-detection-dataset
DATASET_PATH = 'dataset_real.csv'

# مسار حفظ الموديل بعد التدريب
MODEL_PATH = 'model.pkl'

# مسار حفظ الـ Scaler (لتطبيعة البيانات)
SCALER_PATH = 'scaler.pkl'

# نسبة البيانات للاختبار (20% اختبار، 80% تدريب)
TEST_SIZE = 0.2

# random_state: رقم ثابت لضمان نفس النتيجة في كل تشغيل
RANDOM_STATE = 42


def load_and_prepare_data(csv_path: str):
    """
    يحمّل البيانات من ملف CSV ويجهّزها للتدريب

    المعامل:
        csv_path (str): مسار ملف البيانات

    الإرجاع:
        X: المزايا (features) - كل الأعمدة ما عدا الهدف
        y: الهدف (target)    - عمود label (0=شرعي, 1=مزيف)
    """
    print(f"📂 تحميل البيانات من: {csv_path}")

    # نقرأ ملف CSV كـ DataFrame (جدول بيانات)
    df = pd.read_csv(csv_path)

    print(f"✅ تم تحميل {len(df)} سجل")
    print(f"📊 الأعمدة: {list(df.columns)}")

    # نشوف توزيع البيانات (كم شرعي وكم مزيف)
    if 'label' in df.columns:
        print(f"\n📈 توزيع البيانات:")
        print(df['label'].value_counts())
    elif 'status' in df.columns:
        # بعض الـ datasets تستخدم "status" بدل "label"
        df['label'] = df['status'].map({'legitimate': 0, 'phishing': 1})

    # ===== تنظيف البيانات =====

    # نحذف الأعمدة النصية اللي ما يفيدنا في التدريب
    columns_to_drop = ['url', 'domain', 'status', 'id', 'url_length', 'num_dots', 'has_double_slash']
    for col in columns_to_drop:
        if col in df.columns:
            df = df.drop(columns=[col])

    # نعالج القيم الناقصة (NaN) - نحطها صفر
    # fillna: يملأ الخلايا الفاضية بالقيمة المحددة
    df = df.fillna(0)

    # نفصل المزايا عن الهدف
    # X = كل الأعمدة ما عدا 'label'
    # y = عمود 'label' فقط
    X = df.drop(columns=['label'])
    y = df['label']

    print(f"\n✅ عدد المزايا: {X.shape[1]}")
    print(f"✅ أسماء المزايا: {list(X.columns)}")

    return X, y


def train_model(X, y):
    """
    يدرّب موديل Random Forest

    Random Forest يعني: مجموعة من أشجار القرار (Decision Trees)
    كل شجرة تعطي رأيها، والأغلبية تفوز
    نتيجة: أدق وأقل عرضة للـ overfitting

    المعاملات:
        X: المزايا
        y: التصنيفات الصحيحة

    الإرجاع:
        model: الموديل المدرّب
        scaler: أداة تطبيع البيانات
        X_test, y_test: بيانات الاختبار
    """

    # ===== تقسيم البيانات =====
    # train_test_split: يقسم البيانات لجزء تدريب وجزء اختبار
    X_train, X_test, y_train, y_test = train_test_split(
        X, y,
        test_size=TEST_SIZE,        # 20% للاختبار
        random_state=RANDOM_STATE,  # لضمان نفس التقسيم
        stratify=y                  # يضمن نفس النسب في كلا الجزئين
    )

    print(f"\n📊 التقسيم:")
    print(f"   تدريب: {len(X_train)} سجل")
    print(f"   اختبار: {len(X_test)} سجل")

    # ===== تطبيع البيانات =====
    # StandardScaler: يجعل كل المزايا على نفس المقياس
    # مثال: domain_age_days (0-10000) و has_ssl (0 أو 1)
    # بدون تطبيع، الأرقام الكبيرة تسيطر على الموديل
    scaler = StandardScaler()

    # fit_transform: يتعلم المقياس من بيانات التدريب ويطبّقه
    X_train_scaled = scaler.fit_transform(X_train)

    # transform فقط (بدون fit) على بيانات الاختبار
    # نستخدم نفس المقياس اللي تعلمناه من التدريب
    X_test_scaled = scaler.transform(X_test)

    # ===== تدريب الموديل =====
    print("\n🤖 جاري تدريب الموديل...")

    model = RandomForestClassifier(
        n_estimators=100,           # عدد الأشجار في الغابة
        max_depth=20,               # أقصى عمق لكل شجرة
        min_samples_split=5,        # أقل عدد سجلات لتقسيم node
        min_samples_leaf=2,         # أقل عدد سجلات في الأوراق
        class_weight='balanced',    # يعالج عدم التوازن في البيانات
        random_state=RANDOM_STATE,
        n_jobs=-1                   # يستخدم كل cores الجهاز
    )

    # fit: التدريب الفعلي - الموديل يتعلم من البيانات
    model.fit(X_train_scaled, y_train)

    return model, scaler, X_test_scaled, y_test


def evaluate_model(model, X_test, y_test):
    """
    يقيّم أداء الموديل على بيانات الاختبار

    المقاييس:
    - Accuracy: نسبة الإجابات الصحيحة كلها
    - Precision: من اللي قلنا عنهم "مزيف"، كم كانوا فعلاً مزيف؟
    - Recall: من المواقع المزيفة الحقيقية، كم اكتشفناها؟
    - F1-Score: متوسط Precision و Recall
    """
    print("\n📊 تقييم الموديل:")

    # predict: يتنبأ بالتصنيفات على بيانات الاختبار
    y_pred = model.predict(X_test)

    # accuracy_score: يحسب نسبة الإجابات الصحيحة
    accuracy = accuracy_score(y_test, y_pred)
    print(f"✅ الدقة (Accuracy): {accuracy:.2%}")

    # تقرير تفصيلي
    print("\n📋 تقرير التفصيلي:")
    print(classification_report(
        y_test, y_pred,
        target_names=['Legitimate (شرعي)', 'Fake (مزيف)']
    ))

    return accuracy


def save_model(model, scaler, feature_names):
    """
    يحفظ الموديل والـ Scaler كملفات

    joblib: أفضل من pickle لحفظ موديلات scikit-learn
    لأنه أسرع وأكثر كفاءة مع الأرقام الكبيرة
    """
    print(f"\n💾 حفظ الموديل في: {MODEL_PATH}")

    # نحفظ الموديل والـ scaler وأسماء المزايا في قاموس واحد
    model_data = {
        'model': model,
        'scaler': scaler,
        'feature_names': feature_names,  # نحتاجها في main.py
    }

    joblib.dump(model_data, MODEL_PATH)
    print("✅ تم حفظ الموديل بنجاح!")


# ===================================================
# الموديل الاحتياطي (Fallback Model)
# ===================================================
# بعض المواقع الكبيرة (مثل المحمية بـ Cloudflare) تحجب فحص الصفحة
# بس نقدر نعرف عنها معلومات الدومين والأمان (SSL + WHOIS + شكل الرابط)
# لأنها ما تجي من الصفحة نفسها
# فندرّب موديل ثاني يعتمد على هذي المعلومات بس، ونستخدمه لما الصفحة محجوبة
DOMAIN_MODEL_PATH = 'model_domain.pkl'

DOMAIN_FEATURES = [
    'has_at_symbol', 'has_ip_address', 'num_digits_in_domain', 'domain_length',
    'has_https', 'ssl_valid', 'ssl_days_remaining',
    'domain_age_days', 'days_until_expiry', 'is_old_domain',
    'domain_age_known', 'is_saudi_domain',
]


def train_domain_model(X, y):
    """
    يدرّب الموديل الاحتياطي على مزايا الدومين والأمان فقط
    ويحفظه في model_domain.pkl
    """
    print("\n" + "=" * 50)
    print("🛡️ تدريب الموديل الاحتياطي (مزايا الدومين والأمان فقط)")
    print("=" * 50)

    # نختار مزايا الدومين الموجودة في البيانات
    cols = [c for c in DOMAIN_FEATURES if c in X.columns]
    X_domain = X[cols]

    # نفس خطوات الموديل الرئيسي: تقسيم + تطبيع + تدريب + تقييم
    model, scaler, X_test, y_test = train_model(X_domain, y)
    evaluate_model(model, X_test, y_test)

    joblib.dump({'model': model, 'scaler': scaler, 'feature_names': cols}, DOMAIN_MODEL_PATH)
    print(f"💾 تم حفظ الموديل الاحتياطي في: {DOMAIN_MODEL_PATH}")


def create_sample_dataset():
    """
    ينشئ dataset بسيط للتجربة لو ما عندك ملف CSV
    هذا للتطوير فقط - في الإنتاج استخدم dataset حقيقي من Kaggle
    """
    print("⚠️ ما لقينا dataset.csv - نسوي بيانات تجريبية...")

    np.random.seed(RANDOM_STATE)
    n = 1000

    # نسوي بيانات عشوائية تحاكي الواقع
    data = {
        'url_length': np.concatenate([
            np.random.normal(50, 15, n // 2),   # شرعي: URLs قصيرة
            np.random.normal(90, 25, n // 2)    # مزيف: URLs طويلة
        ]),
        'num_dots': np.concatenate([
            np.random.randint(1, 4, n // 2),
            np.random.randint(3, 8, n // 2)
        ]),
        'has_at_symbol': np.concatenate([
            np.zeros(n // 2),
            np.random.binomial(1, 0.3, n // 2)
        ]),
        'has_double_slash': np.concatenate([
            np.zeros(n // 2),
            np.random.binomial(1, 0.2, n // 2)
        ]),
        'has_ip_address': np.concatenate([
            np.zeros(n // 2),
            np.random.binomial(1, 0.25, n // 2)
        ]),
        'has_https': np.concatenate([
            np.ones(n // 2),
            np.random.binomial(1, 0.4, n // 2)
        ]),
        'ssl_valid': np.concatenate([
            np.ones(n // 2),
            np.random.binomial(1, 0.3, n // 2)
        ]),
        'domain_age_days': np.concatenate([
            np.random.normal(2000, 500, n // 2),
            np.random.normal(150, 80, n // 2)
        ]).clip(0),
        'has_contact_page': np.concatenate([
            np.random.binomial(1, 0.9, n // 2),
            np.random.binomial(1, 0.3, n // 2)
        ]),
        'has_about_page': np.concatenate([
            np.random.binomial(1, 0.85, n // 2),
            np.random.binomial(1, 0.25, n // 2)
        ]),
        'has_privacy_policy': np.concatenate([
            np.random.binomial(1, 0.95, n // 2),
            np.random.binomial(1, 0.2, n // 2)
        ]),
        'scam_word_count': np.concatenate([
            np.random.poisson(0.2, n // 2),
            np.random.poisson(3, n // 2)
        ]),
        'urgency_word_count': np.concatenate([
            np.random.poisson(0.3, n // 2),
            np.random.poisson(4, n // 2)
        ]),
        'legitimate_word_count': np.concatenate([
            np.random.poisson(5, n // 2),
            np.random.poisson(1, n // 2)
        ]),
        'label': np.concatenate([np.zeros(n // 2), np.ones(n // 2)])
    }

    df = pd.DataFrame(data)
    # نخلط البيانات عشوائياً
    df = df.sample(frac=1, random_state=RANDOM_STATE).reset_index(drop=True)
    df.to_csv(DATASET_PATH, index=False)
    print(f"✅ تم إنشاء {n} سجل تجريبي في {DATASET_PATH}")


# ===================================================
# نقطة الدخول الرئيسية
# ===================================================
if __name__ == '__main__':
    print("=" * 50)
    print("🚀 بدء تدريب الموديل")
    print("=" * 50)

    # لو ما في dataset، نسوي واحد تجريبي
    if not os.path.exists(DATASET_PATH):
        create_sample_dataset()

    # 1. نحمّل البيانات
    X, y = load_and_prepare_data(DATASET_PATH)

    # 2. ندرّب الموديل
    model, scaler, X_test, y_test = train_model(X, y)

    # 3. نقيّم الأداء
    evaluate_model(model, X_test, y_test)

    # 4. نحفظ الموديل
    save_model(model, scaler, list(X.columns))

    # 5. ندرّب الموديل الاحتياطي (للمواقع اللي تحجب فحص الصفحة)
    train_domain_model(X, y)

    print("\n✅ اكتمل التدريب! الموديل جاهز للاستخدام.")
    print("الآن شغّل: python main.py")