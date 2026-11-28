"""
feature_extractor.py
مسار الملف: backend/feature_extractor.py
================================================
مهمة هذا الملف:
يفتح أي موقع إلكتروني ويستخرج منه مزايا (features)
نستخدمها لتدريب الموديل والتنبؤ بالمواقع المزيفة

المزايا اللي نستخرجها:
1. مزايا تقنية  → SSL، عمر الدومين، طول URL
2. مزايا نصية   → كلمات مشبوهة، جودة المحتوى ---SCAM WORDS --- URGENCY WORDS
3. مزايا هيكلية → وجود صفحات Contact/About/Policy
================================================
"""

import re
import ssl
import socket
import requests
import whois
import nltk
from bs4 import BeautifulSoup
from datetime import datetime
from urllib.parse import urlparse

# نحمّل قائمة stop words من NLTK (كلمات شائعة مثل: the, is, at)
# مطلوبة لتحليل النصوص
try:
    nltk.data.find('corpora/stopwords')
except LookupError:
    # إذا ما موجودة، نحملها تلقائياً
    nltk.download('stopwords', quiet=True)


# ===================================================
# قوائم الكلمات المشبوهة
# ===================================================

# كلمات تدل على إلحاح مصطنع - شائعة في المواقع المزيفة
URGENCY_WORDS = [
    'limited time', 'act now', 'urgent', 'expires today',
    'last chance', 'don\'t miss', 'hurry', 'today only',
    'flash sale', 'ending soon'
]

# كلمات تدل على عروض غير واقعية
SCAM_WORDS = [
    'free iphone', 'winner', 'congratulations', 'claim now',
    'guaranteed', 'risk free', '100% free', 'no credit card',
    'make money fast', 'work from home'
]

# كلمات تدل على موقع شرعي
LEGITIMATE_WORDS = [
    'privacy policy', 'terms of service', 'return policy',
    'customer service', 'contact us', 'about us', 'shipping',
    'refund', 'faq', 'support'
]


def extract_features(url: str) -> dict:
    """
    الدالة الرئيسية - تستخرج كل المزايا من موقع واحد

    المعامل:
        url (str): رابط الموقع المراد تحليله

    الإرجاع:
        dict: قاموس يحتوي على كل المزايا بشكل أرقام (0 و 1)
              لأن الموديل يفهم الأرقام بس، مو النصوص

    مثال:
        features = extract_features("https://amazon.com")
        # {'has_ssl': 1, 'domain_age_days': 9500, ...}
    """
    features = {}

    # نستخرج المزايا من كل مصدر
    features.update(_extract_url_features(url))
    features.update(_extract_ssl_features(url))
    features.update(_extract_domain_features(url))
    features.update(_extract_content_features(url))

    return features


def _extract_url_features(url: str) -> dict:
    """
    يستخرج مزايا من الـ URL نفسه (بدون ما يفتح الموقع)

    لماذا؟ لأن المواقع المزيفة غالباً:
    - URLs طويلة جداً
    - فيها أرقام كثيرة
    - فيها رموز غريبة مثل @ أو //
    """
    # urlparse: يحلل الـ URL ويقسمه لأجزاء
    # مثال: https://shop.example.com/products
    # → scheme: https, netloc: shop.example.com, path: /products
    parsed = urlparse(url)

    return {
        # طول الـ URL الكامل
        'url_length': len(url),

        # عدد النقاط في الدومين (subdomain.domain.com = 2 نقطة)
        # المواقع المزيفة أحياناً تحط نقاط كثيرة
        'num_dots': url.count('.'),

        # هل الـ URL فيه رمز @ ؟
        # المواقع المزيفة تستخدمه للتمويه: http://real.com@fake.com
        'has_at_symbol': 1 if '@' in url else 0,

        # هل فيه // بعد الـ protocol ؟
        # مثال مشبوه: http://real.com//fake.com
        'has_double_slash': 1 if '//' in parsed.path else 0,

        # هل الـ URL فيه IP address بدل دومين؟
        # مثال مشبوه: http://192.168.1.1/shop
        'has_ip_address': 1 if _is_ip_address(parsed.netloc) else 0,

        # عدد الأرقام في الدومين
        'num_digits_in_domain': sum(c.isdigit() for c in parsed.netloc),

        # طول اسم الدومين فقط
        'domain_length': len(parsed.netloc),
    }


def _is_ip_address(hostname: str) -> bool:
    """
    يتحقق إذا الـ hostname هو IP address

    مثال:
        _is_ip_address("192.168.1.1") → True
        _is_ip_address("amazon.com")  → False
    """
    # regex: نمط للبحث عن IP address (4 أرقام مفصولة بنقاط)
    ip_pattern = re.compile(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$')
    return bool(ip_pattern.match(hostname))


def _extract_ssl_features(url: str) -> dict:
    """
    يتحقق من شهادة SSL

    SSL مهم لأن:
    - المواقع الشرعية دايماً تستخدم HTTPS
    - بعض المواقع المزيفة ما تكلّف نفسها تحصل على SSL
    - لكن انتبه: بعض المزيفة عندها SSL! لذا مزية واحدة ما تكفي
    """
    parsed = urlparse(url)
    hostname = parsed.netloc

    # هل الرابط يبدأ بـ https؟
    has_https = 1 if url.startswith('https://') else 0

    ssl_valid = 0
    ssl_days_remaining = 0

    try:
        # نحاول نتصل بالموقع ونجيب معلومات SSL
        context = ssl.create_default_context()
        conn = context.wrap_socket(
            socket.socket(socket.AF_INET),
            server_hostname=hostname
        )
        # timeout=5: ننتظر 5 ثواني بس
        conn.settimeout(5)
        conn.connect((hostname, 443))  # 443 هو port الـ HTTPS

        # نجيب تاريخ انتهاء الشهادة
        cert = conn.getpeercert()
        expire_date_str = cert['notAfter']

        # نحوّل التاريخ من string لـ datetime
        expire_date = datetime.strptime(expire_date_str, '%b %d %H:%M:%S %Y %Z')

        # نحسب كم يوم باقي قبل انتهاء الشهادة
        days_remaining = (expire_date - datetime.now()).days

        ssl_valid = 1 if days_remaining > 0 else 0
        ssl_days_remaining = max(0, days_remaining)
        conn.close()

    except Exception:
        # أي خطأ = ما في SSL صحيح
        pass

    return {
        'has_https': has_https,
        'ssl_valid': ssl_valid,
        'ssl_days_remaining': ssl_days_remaining,
    }


def _extract_domain_features(url: str) -> dict:
    """
    يستخرج معلومات الدومين من WHOIS

    WHOIS هو قاعدة بيانات تحتوي على معلومات تسجيل الدومينات
    نستخدمه لمعرفة:
    - متى سُجّل الدومين (المزيفة عادة جديدة)
    - متى ينتهي (المزيفة تسجّل لفترة قصيرة)
    - هل الدومين سعودي .sa (يحتاج سجل تجاري أو هوية سعودية - صعب على المحتال)
    """
    parsed = urlparse(url)
    hostname = parsed.netloc.split(':')[0].lower()  # نحذف الـ port لو موجود

    # ===== مزية جديدة 1: هل الدومين سعودي؟ =====
    # دومينات .sa (مثل .com.sa و .sa) ما تنسجّل إلا بسجل تجاري أو هوية سعودية
    is_saudi_domain = 1 if hostname.endswith('.sa') else 0

    # قيم افتراضية لو ما قدرنا نعرف العمر
    domain_age_days = 0
    days_until_expiry = 0

    # ===== مزية جديدة 2: هل قدرنا نعرف عمر الدومين؟ =====
    # بعض الدومينات (مثل .sa) ما تعطي تاريخ التسجيل في WHOIS
    # بدون هذي المزية، الموديل يحسب "ما نعرف العمر" = "الموقع جديد" وهذا ظلم
    domain_age_known = 0

    try:
        # نجيب معلومات الدومين من WHOIS
        domain_info = whois.whois(hostname)

        creation_date = domain_info.creation_date
        expiration_date = domain_info.expiration_date

        # أحياناً يرجع قائمة بدل تاريخ واحد، نأخذ الأول
        if isinstance(creation_date, list):
            creation_date = creation_date[0]
        if isinstance(expiration_date, list):
            expiration_date = expiration_date[0]

        # نحسب عمر الدومين بالأيام
        # replace(tzinfo=None): نشيل المنطقة الزمنية عشان ما يصير خطأ في الطرح
        if isinstance(creation_date, datetime):
            domain_age_days = (datetime.now() - creation_date.replace(tzinfo=None)).days
            domain_age_known = 1

        # نحسب كم يوم باقي للانتهاء
        if isinstance(expiration_date, datetime):
            days_until_expiry = (expiration_date.replace(tzinfo=None) - datetime.now()).days

    except Exception:
        # WHOIS فشل - نخلي القيم صفر و domain_age_known = 0
        # والموديل يعرف إن العمر "غير معروف" مو "جديد"
        pass

    return {
        # عمر الدومين بالأيام (المزيفة عادة أقل من 180 يوم)
        'domain_age_days': domain_age_days,

        # كم يوم باقي للانتهاء (المزيفة تسجل لفترة قصيرة)
        'days_until_expiry': days_until_expiry,

        # هل الدومين قديم؟ (أكثر من سنة = أكثر ثقة)
        'is_old_domain': 1 if domain_age_days > 365 else 0,

        # هل قدرنا نعرف العمر؟ (1 = نعم، 0 = ما نعرف)
        'domain_age_known': domain_age_known,

        # هل الدومين سعودي .sa ؟
        'is_saudi_domain': is_saudi_domain,
    }


def _extract_content_features(url: str) -> dict:
    """
    يفتح الموقع ويحلل محتواه النصي

    نستخدم:
    - requests: لتحميل صفحة الموقع
    - BeautifulSoup: لتحليل HTML واستخراج النصوص
    - NLTK: لتحليل الكلمات
    """

    # قيم افتراضية لو فشل تحميل الموقع
    default = {
        'has_contact_page': 0,
        'has_about_page': 0,
        'has_privacy_policy': 0,
        'has_return_policy': 0,
        'urgency_word_count': 0,
        'scam_word_count': 0,
        'legitimate_word_count': 0,
        'text_length': 0,
        'num_images': 0,
        'num_links': 0,
        'num_forms': 0,
        # ما قدرنا نفتح الصفحة أصلاً - نعتمد على الموديل الاحتياطي
        'page_blocked': 1,
    }

    try:
        # نحمّل صفحة الموقع
        # headers: نتظاهر إننا متصفح عادي لتجنب الحظر
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        response = requests.get(url, headers=headers, timeout=10, verify=False)

        # BeautifulSoup: يحوّل HTML لهيكل نقدر نبحث فيه
        soup = BeautifulSoup(response.content, 'html.parser')

        # نجيب كل النصوص من الصفحة
        text = soup.get_text().lower()  # lower: نحول لحروف صغيرة للمقارنة

        # ===== نتحقق من وجود الصفحات المهمة =====
        # نبحث في كل الروابط
        all_links = soup.find_all('a', href=True)
        link_texts = [a.get_text().lower() for a in all_links]
        link_hrefs = [a['href'].lower() for a in all_links]
        all_link_content = ' '.join(link_texts + link_hrefs)

        # ===== هل الموقع حجب الفحص الآلي؟ =====
        # بعض المواقع (مثل المحمية بـ Cloudflare) تعطينا صفحة تحقق بدل المتجر
        # لو حللناها بنحكم على الموقع غلط - فنعلّم عليها ونخلي السيرفر يقول "تعذّر التحليل"
        blocked_signs = ['just a moment', 'attention required', 'captcha', 'cf-chl',
                         'access denied', 'verify you are human', 'are you a robot']
        raw_html = response.text.lower()
        looks_blocked = response.status_code in (401, 403, 429, 503) or any(s in raw_html for s in blocked_signs)

        # ونفس الشي لو الصفحة شبه فاضية (أقل من 3 روابط) - غالباً مبنية بالجافاسكربت (مثل نون)
        # يعني ما نقدر نقرا محتواها، فنعتمد على الموديل الاحتياطي (الدومين والأمان)
        page_blocked = 1 if (looks_blocked and len(all_links) < 5) or len(all_links) < 3 else 0

        # كلمات نبحث عنها بالإنجليزي والعربي - لو لقينا أي وحدة منها نعتبر الصفحة موجودة
        contact_words = ['contact', 'support', 'help', 'تواصل', 'اتصل', 'مساعدة', 'الدعم']
        about_words = ['about', 'من نحن', 'عن المتجر', 'عن الشركة', 'تعرف علينا']
        privacy_words = ['privacy', 'الخصوصية']
        return_words = ['return', 'refund', 'استرجاع', 'استبدال', 'إرجاع']

        has_contact = 1 if any(w in all_link_content for w in contact_words) else 0
        has_about = 1 if any(w in all_link_content for w in about_words) else 0
        has_privacy = 1 if any(w in all_link_content or w in text for w in privacy_words) else 0
        has_return = 1 if any(w in all_link_content or w in text for w in return_words) else 0

        # ===== نحسب الكلمات المشبوهة =====
        urgency_count = sum(1 for w in URGENCY_WORDS if w in text)
        scam_count = sum(1 for w in SCAM_WORDS if w in text)
        legit_count = sum(1 for w in LEGITIMATE_WORDS if w in text)

        # ===== نحسب العناصر في الصفحة =====
        num_images = len(soup.find_all('img'))
        num_links = len(all_links)
        # forms: نماذج الإدخال (المزيفة تكثر منها لسرقة البيانات)
        num_forms = len(soup.find_all('form'))

        return {
            'has_contact_page': has_contact,
            'has_about_page': has_about,
            'has_privacy_policy': has_privacy,
            'has_return_policy': has_return,
            'urgency_word_count': urgency_count,
            'scam_word_count': scam_count,
            'legitimate_word_count': legit_count,
            'text_length': len(text),
            'num_images': num_images,
            'num_links': num_links,
            'num_forms': num_forms,
            'page_blocked': page_blocked,
        }

    except Exception:
        return default