# 🛡️ Fake Store Detector

**An AI-powered tool that checks whether any online store is trustworthy, with extra support for Arabic and Saudi (`.sa`) stores.**

Paste a store link, and the app analyses the website (SSL, domain age, contact/privacy pages, suspicious wording and more) and returns a **Trust Score** from 0 to 100 with a clear verdict.

> 🎓 Graduation project. Bilingual interface: **Arabic / English** 🌐

### 🔗 Live demo: **https://fake-store-detector.onrender.com**
*(Free hosting: the first visit after a period of inactivity can take ~50 seconds to wake up.)*

---

## 📸 Screenshots

| Trusted store (English) | Verify before buying (Arabic) | Site blocks automated checks |
|---|---|---|
| ![Trusted](docs/result-trusted-en.png) | ![Verify](docs/result-verify-ar.png) | ![Blocked](docs/result-blocked-ar.png) |

---

## ✨ Features

- **Trust Score (0–100)** with three clear verdicts:
  - 🟢 **80–100**: Trusted store
  - 🟡 **50–79**: Verify before buying (check commercial registration / "Maroof")
  - 🔴 **below 50**: Suspicious store
- **Arabic-aware analysis**: detects pages such as "تواصل معنا" and "من نحن", not just English keywords
- **Saudi `.sa` domain support**: `.sa` domains require Saudi commercial registration, which is used as a trust signal. Domains whose age can't be retrieved are treated as *unknown*, not *new*
- **Fallback model for protected sites**: if a site blocks page analysis (e.g. Cloudflare), a second model scores it using only domain and security signals (SSL, WHOIS age, `.sa`, URL shape), and the app says so clearly instead of wrongly flagging the store
- **Bilingual UI** with automatic right-to-left / left-to-right layout
- Press **Enter** to analyse

---

## 🧠 How it works

```
 Store URL ──► Feature extraction ──► Random Forest model ──► Trust Score + verdict
               (Python / FastAPI)       (scikit-learn)          (Flutter app)
```

**23 features** are extracted from each website, for example:

| Category | Examples |
|---|---|
| Security | valid SSL certificate, HTTPS, days until certificate expiry |
| Domain | domain age, days until domain expiry, age known?, Saudi `.sa` domain |
| Structure | contact / about / privacy / return-policy pages, number of links, images and forms |
| Content | scam words, urgency words ("limited time", "act now"), page text length |

---

## 📊 Dataset & results

The model is trained on **222 real websites**, collected with the project's own scripts:

| Class | Count | Source |
|---|---|---|
| ✅ Legitimate | 111 | Major Saudi & global stores, smaller Saudi `.sa` stores, and real product/category pages |
| ❌ Fraudulent | 111 | Live phishing / scam sites from the [OpenPhish](https://openphish.com) public feed |

**5-fold cross-validation accuracy: ~94%**

> Note: many fraudulent samples are phishing pages impersonating stores and brands, used as a proxy for fake stores.

### Challenges found and solved during development
- Arabic pages were misread (encoding) and Arabic page names weren't detected → fixed decoding and added Arabic keywords
- `.sa` domains returned no WHOIS creation date, so Saudi stores looked "brand new" → added `domain_age_known` and `is_saudi_domain` features
- The model learned "long URL = fake" because legitimate samples were only homepages → added real product pages and removed URL-length features
- Cloudflare-protected stores were flagged as fraud → added detection of bot-protection pages
- Once hosted in the cloud, big stores (e.g. Jarir, Salla) blocked the server's data-centre IP → added a **fallback model** trained on domain and security features only (~97% cross-validation accuracy)

---

## 🛠️ Tech stack

- **Backend:** Python, FastAPI, scikit-learn (Random Forest), BeautifulSoup, python-whois
- **Frontend:** Flutter (web / mobile / desktop)

---

## 🚀 Run locally

### 1. Backend
```bash
cd backend
pip install -r requirements.txt
python main.py
```
The API runs at `http://localhost:8000` (docs at `/docs`).

### 2. App
```bash
cd app
flutter pub get
flutter run -d chrome
```

### Retrain the model (optional)
```bash
cd backend
python collect_data.py   # reads urls_legit.txt / urls_fake.txt -> dataset_real.csv
python train.py          # trains and saves model.pkl
```

> ⚠️ `backend/urls_fake.txt` and `dataset_real.csv` contain **real malicious URLs**. Do not open them in a browser.

---

## 📁 Project structure

```
fake-store-detector/
├── backend/
│   ├── main.py                    # FastAPI server (/analyze, /health)
│   ├── feature_extractor.py       # extracts features from a website
│   ├── train.py                   # trains the Random Forest model
│   ├── collect_data.py            # builds the dataset from URL lists
│   ├── update_domain_features.py  # adds domain features to existing data
│   ├── dataset_real.csv           # 222 labelled websites
│   ├── model.pkl                  # main model (all 23 features)
│   ├── model_domain.pkl           # fallback model (domain & security features only)
│   └── web/                       # Flutter web build served by the backend
├── app/                           # Flutter application
│   └── lib/
│       ├── lang.dart              # Arabic / English switching
│       ├── screens/               # home & result screens
│       └── service/               # API client
└── docs/                          # screenshots
```

---

## ⚠️ Limitations & future work

- The scraper reads **static HTML only**. Sites that build their pages with JavaScript may show missing pages (e.g. a privacy policy) even when they exist. *Future: render pages with a headless browser (Playwright).*
- WHOIS data is unavailable for some domains (e.g. `.sa`), so domain age can be unknown.
- Larger and more diverse datasets (especially small, new legitimate stores) would improve accuracy.

---

## ⚖️ Disclaimer

Results are **AI-based guidance, not a guarantee**. Always verify a store yourself (commercial registration, "Maroof" verification, reviews) before paying.

---

**Author:** Abdulrahman Hassan · [GitHub](https://github.com/abdualrhman-24)
