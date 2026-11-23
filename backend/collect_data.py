"""
collect_data.py
يجمع بيانات حقيقية: يفتح كل رابط في urls_legit.txt و urls_fake.txt
ويستخرج مزاياه بنفس دالة extract_features ويحفظها في dataset_real.csv
لتشغيله: python collect_data.py
"""
import os
import requests
import pandas as pd
import urllib3
from feature_extractor import extract_features

urllib3.disable_warnings()  # نخفي تحذيرات SSL المزعجة

OUTPUT_PATH = 'dataset_real.csv'
HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}


def read_urls(path):
    """يقرأ الروابط من ملف نصي (رابط في كل سطر) ويتجاهل الأسطر الفاضية"""
    if not os.path.exists(path):
        print(f"⚠️ ما لقينا {path}")
        return []
    with open(path, encoding='utf-8') as f:
        return [line.strip() for line in f if line.strip() and not line.startswith('#')]


def site_is_alive(url):
    """يتأكد إن الموقع يفتح - لو ما فتح نتجاهله عشان ما نحط بيانات فاضية"""
    try:
        r = requests.get(url, headers=HEADERS, timeout=10, verify=False)
        return r.status_code < 400
    except Exception:
        return False


# لو فيه بيانات من قبل نحتفظ فيها ونكمل عليها بدل ما نبدأ من الصفر
if os.path.exists(OUTPUT_PATH):
    old = pd.read_csv(OUTPUT_PATH)
    rows = old.to_dict('records')
    done_urls = set(old['url'])
    print(f"📦 عندنا {len(rows)} موقع محفوظ من قبل - بنضيف عليها")
else:
    rows = []
    done_urls = set()

for path, label in [('urls_legit.txt', 0), ('urls_fake.txt', 1)]:
    urls = read_urls(path)
    print(f"\n📂 {path}: {len(urls)} رابط")
    for i, url in enumerate(urls, 1):
        print(f"[{i}/{len(urls)}] {url} ... ", end='', flush=True)
        if url in done_urls:
            print("⏭️ موجود من قبل")
            continue
        if not site_is_alive(url):
            print("❌ ما فتح - تخطيناه")
            continue
        features = extract_features(url)
        features['url'] = url      # نحفظ الرابط للمراجعة (train.py يحذفه تلقائياً)
        features['label'] = label  # 0 = شرعي ، 1 = مزيف
        rows.append(features)
        print("✅")

df = pd.DataFrame(rows)
df.to_csv(OUTPUT_PATH, index=False, encoding='utf-8-sig')
print(f"\n✅ تم حفظ {len(df)} موقع في {OUTPUT_PATH}")
if len(df):
    print(df['label'].value_counts().rename({0: 'شرعي', 1: 'مزيف'}))