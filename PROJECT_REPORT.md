# KARAR PUSULASI — Proje Raporu

## 1. Amaç ve Kapsam

KARAR PUSULASI, kullanıcının 2–5 alternatif arasında şeffaf, tekrarlanabilir ve gerekçeli karar vermesini sağlayan tek klasörlük bir web uygulamasıdır. Uygulama; ağırlıklı normalizasyon, eksik bilgi yönetimi, iki ayrı Random Forest sınıflandırıcısı, kurallı metin analizi, what-if senaryoları, kalıcı SQLite kayıtları ve Türkçe PDF raporları tek bir arayüzde birleştirir.

Çalışma anında harici API, LLM veya canlı internet verisi kullanılmaz. Eğitim verisi açıkça **sentetik demo verisi** olarak etiketlenmiştir.

## 2. Tek Mimari, Tek Port

```
decision-compass/
├── run.py                     # tek komut kurulum + hazırlık + başlatma
├── start.bat / start.sh       # çift tıklama / kabuk başlatıcıları
├── requirements.txt
├── backend/app/
│   ├── main.py                # FastAPI + /api + derlenmiş SPA sunumu (127.0.0.1:8765)
│   ├── config.py              # yollar, port, model parametreleri
│   ├── schemas/decision.py    # Pydantic doğrulama (ağırlık %100, 2-5 alternatif, negatif reddi)
│   ├── algorithms/
│   │   ├── weighted.py        # min-max normalizasyon + ağırlıklı puan + sıfıra bölme koruması
│   │   ├── missing.py         # eksik kriter çıkarma, bütçe aşımı, eksik bilgi soruları
│   │   ├── analysis.py        # 10 bölümlü şeffaf kurallı analiz + senaryolar + what-if karşılaştırma
│   │   └── pdf_report.py      # ReportLab Türkçe PDF üretimi
│   ├── ml/{dataset,train,predictor}.py
│   ├── database/{db,seed}.py  # SQLite CRUD, istatistik ve demo tohumlama
│   ├── services/decision_service.py
│   └── api/{decisions,ml,meta}.py
├── data/                      # decision_training.csv (650 satır) + decision_compass.db
├── ml/saved_models/           # iki joblib modeli + feature_names.json + model_metrics.json
├── ml/{train,evaluate}.py     # CLI eğitim ve değerlendirme
├── reports/                   # üretilen PDF raporları
├── frontend/                  # React + TS + Vite + Tailwind + Recharts + Lucide + Vitest
└── docs/, README.md, PROJECT_REPORT.md, TEST_REPORT.md
```

React arayüzü `frontend/dist` altına derlenir ve aynı FastAPI süreci tarafından tek porttan sunulur. Vite geliştirme sunucusuna gerek yoktur; `vite.config.ts` içindeki `/api` proxy yalnızca geliştirme içindir.

## 3. Otomatik Kurulum ve Başlatma Akışı

`python run.py` (veya `start.bat` / `start.sh`) sırayla:
1. Gerekli Python paketlerini `importlib.util.find_spec` ile denetler, eksikse `pip install -r requirements.txt` çalıştırır.
2. Sistemde Node.js yoksa `.runtime/` altına Node v22.14.0 indirir; `frontend/node_modules` yoksa `npm ci`/`install` yapar. Windows'ta `npm.ps1` yürütme ilkesi sorununu aşmak için `node.exe .../npm-cli.js` doğrudan çağrılır.
3. `frontend/dist/index.html` yoksa veya `src/` dosyaları derlemeden yeniyse `npm run build` ile arayüzü derler.
4. `ensure_dataset` (yoksa 650 satır), `train_models(force=False)` (yoksa eğit + joblib kaydet), `init_db` ve `seed_demo_if_empty` ile veri katmanını hazırlar.
5. `uvicorn.run("backend.app.main:app", ...)` ile sunucuyu başlatır ve varsayılan olarak tarayıcıyı açar.

Kayıtlı kararlar SQLite'ta tutulduğu için restart sonrası korunur; tema tercihi LocalStorage'da (`dc-theme`) saklanır.

## 4. Algoritma ve Doğrulama Kararları

### 4.1 Ağırlıklı Puanlama
- Her aktif kriter için tüm alternatifler arasında min-max normalizasyonu: fayda `(X - Min)/(Maks - Min)`, maliyet `(Maks - X)/(Maks - Min)`.
- `Maks == Min` ise normalizasyon `0` döner; sıfıra bölme engellenir.
- Puan `Σ (etkin ağırlık × normalize değer) × 100` ile hesaplanır, 0–100 aralığındadır.
- Ağırlık toplamı `%100` değilse Pydantic ve arayüz analizi reddeder.
- Negatif maliyet/değerler ve 6+ alternatif reddedilir; 2–5 alternatif kabul edilir.

### 4.2 Eksik Bilgi politikası
- Bir kriterde en az bir alternatifin değeri eksikse o kriter tüm alternatifler için karşılaştırmadan çıkarılır; kalan aktif kriterlerin ağırlıkları `%100`'e yeniden ölçeklenir ve kullanıcıya açık uyarı verilir.
- Eksik değer asla tahmin edilerek doldurulmaz. Random Forest tahmini için gerekli alanlar eksikse `available: false` ve gerekçe döner.
- Bütçe aşımı, eksik bağlam alanları (bütçe, zaman sınırı, risk toleransı) ve eksik alternatif değerleri için kullanıcıya yönlendirici sorular üretilir.

### 4.3 Şeffaf Kurallı Analiz Motoru
Analiz metinleri sabit şablon değil, gerçek girdilerden ve sıralamadan türetilen koşullu kurallarla üretilir. `llm_connected: false`, `engine_label: "Kurallı Analiz Motoru (LLM bağlantısı yapılandırılmadı)"` alanları arayüzde, API'de ve PDF'te açıkça gösterilir. On zorunlu bölüm: güçlü/zayıf alternatif, puan farkı, avantajlar, dezavantajlar, riskler, eksik bilgi soruları, önceliklere uygunluk, uzun vadeli etkiler, alternatif senaryolar, genel değerlendirme ve sonuç/öneri (alternatif bazlı notlarla birlikte).

### 4.4 Random Forest Modelleri
- `data/decision_training.csv`: 650 satır, tam 12 kolon; etiketler rastgele değil, bütçe oranı, kalite/fayda, zaman baskısı, risk seviyesi ve risk toleransı ilişkilerini yansıtan açıklanabilir kurallarla üretilir. Sentetik demo verisi olduğu her yerde belirtilir.
- İki bağımsız `RandomForestClassifier`: uygunluk (`suitability_label`, 3 sınıf) ve risk (`risk_label`, 3 sınıf). Parametreler: `n_estimators=120` (≥100), `max_depth=9`, `random_state=42`, `class_weight="balanced"`, stratified `%80/%80` eğitim/test bölümü (520/130 satır), joblib kayıt/yükleme.
- Test metrikleri (gerçek test bölümü): uygunluk accuracy `0.8308`, F1 `0.8278`; risk accuracy `0.9308`, F1 `0.9307`. Confusion matrix, classification report ve feature importance `Model Performansı` sayfasında ve `/api/ml/metrics` üzerinden sunulur.
- Tahminler ağırlıklı puandan bağımsızdır; olasılıklar kesin doğruluk veya başarı garantisi olarak sunulmaz.

### 4.5 What-if Yalıtımı
What-if hesaplaması yeni bir geçici sonuç üretir `what-if` senaryoları ayrı tabloda saklanır; ana analiz kaydı ve sıralaması değişmez. Ağırlık kaydırıcıları kalan ağırlıkları otomatik olarak `%100`'e tamamlar.

### 4.6 PDF Rapor
ReportLab ile Türkçe karakter desteği (`C:/Windows/Fonts/arial.ttf`, bulunamazsa yerleşik font) üretilir. Rapor tarih, analiz numarası, kriter ağırlıkları, gerçek puanlar/katkılar, bütçe ve eksik bilgi uyarıları, RF tahminleri, kurallı analiz bölümleri, senaryolar ve şeffaflık notlarını içerir; `reports/analysis_{id}.pdf` yoluna kaydedilir ve indirilebilir.

## 5. Arayüz ve Tasarım

Dark tema varsayılan, light tema geçişi LocalStorage ile kalıcıdır. Sabit sol menü, mobil üst menü, yuvarlatılmış kartlar, belirtilen renk paleti (`#0B132B` lacivert, `#1B263B` kart, `#E8EDF5` metin, `#2EC4B6` turkuaz, `#3A86FF` mavi, `#F5A642` turuncu, `#2ECC71` yeşil, `#E63946` kırmızı) ve responsive grid kullanılır. Tüm 9 sayfa tek menüden erişilebilir; grafikler Recharts ile gerçek hesaplanan verilerden çizilir.

## 6. Demo Senaryo (Spesifikasyon)

`Hangi eğitim programına katılmalıyım? (Örnek Demo)`: kriterler Fiyat 30, Kalite 25, Zaman 15, Risk 15, Uzun vadeli fayda 15; A 3000 TL / B 1800 TL / C 4500 TL; bütçe 3500 TL; varsayılan demo varsayımları `time_limit=6`, `risk_tolerance=4`. Algoritmik sonuç: A `82.92`, B `56.25`, C `40.00`; C için `1000 TL` bütçe aşımı uyarısı; RF uygunluk/risk tahminleri ayrı gösterilir. Değerler kodda sabitlenmemiş, her açılışta hesaplanır.
