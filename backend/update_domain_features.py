"""
update_domain_features.py
يضيف المزايا الجديدة (domain_age_known و is_saudi_domain) للبيانات القديمة
بدون ما يفتح المواقع - يحتاج بس اسم الدومين (WHOIS)
عشان ما نخسر المواقع المزيفة اللي انحذفت

لتشغيله مرة وحدة: python update_domain_features.py
"""
import shutil
import pandas as pd
from feature_extractor import _extract_domain_features

DATA_PATH = 'dataset_real.csv'

# نسخة احتياطية قبل أي تعديل
shutil.copy(DATA_PATH, 'dataset_real_backup.csv')
print("💾 سوينا نسخة احتياطية: dataset_real_backup.csv")

df = pd.read_csv(DATA_PATH)
print(f"📂 {len(df)} موقع - نحدّث مزايا الدومين...\n")

for i, url in enumerate(df['url']):
    print(f"[{i + 1}/{len(df)}] {url}")
    new_values = _extract_domain_features(url)
    for column, value in new_values.items():
        df.loc[i, column] = value

df.to_csv(DATA_PATH, index=False, encoding='utf-8-sig')
print(f"\n✅ تم تحديث {len(df)} موقع في {DATA_PATH}")
print("\nعدد المواقع اللي عمرها معروف (1) وغير معروف (0):")
print(pd.crosstab(df['label'].map({0: 'شرعي', 1: 'مزيف'}), df['domain_age_known']))
print("\nعدد المواقع السعودية .sa:")
print(pd.crosstab(df['label'].map({0: 'شرعي', 1: 'مزيف'}), df['is_saudi_domain']))