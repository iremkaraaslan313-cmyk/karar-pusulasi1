# KARAR PUSULASI — Yapay Zekâ Destekli Akıllı Karar Analiz Sistemi

Tek klasörde çalışan, internete ihtiyaç duymayan, gerçek ağırlıklı puanlama ve iki ayrı Random Forest modeliyle desteklenen Türkçe karar analizi uygulaması.

## Hızlı Başlatma

Tek komut:

```bash
python run.py
```

Windows'ta çift tıklama: **`start.bat`** · Linux/macOS: **`./start.sh`**

Başlatıcı otomatik olarak:
1. Eksik Python paketlerini kontrol eder ve `requirements.txt` ile kurar.
2. Node.js yoksa projeye yerel `.runtime/` altına indirir; `frontend/node_modules` eksikse `npm ci`/`npm install` çalıştırır.
3. `frontend/dist` yoksa veya kaynak dosyalar derlemeden yeniyse React arayüzünü derler.
4. `data/decision_training.csv` yoksa 650 satırlık sentetik veri setini üretir; `ml/saved_models/` altındaki iki Random Forest modeli yoksa eğitir ve kaydeder; SQLite veritabanını ve örnek demo analizi hazırlar.
5. Tek FastAPI sunucusunu `http://127.0.0.1:8765` adresinde başlatır ve tarayıcıyı açar. Dashboard açılış sayfasıdır.

Seçenekler: `python run.py --no-browser`, `python run.py --port 9000`

## Teknoloji Yığını

| Katman | Teknolojiler |
| --- | --- |
| Arayüz | React 18 + TypeScript + Vite + Tailwind CSS + Recharts + Lucide |
| Sunucu | Python + FastAPI + Pydantic + Uvicorn |
| ML | scikit-learn `RandomForestClassifier`, Pandas, NumPy, joblib |
| Kalıcılık | SQLite (`data/decision_compass.db`) + LocalStorage (tema tercihi) |
| Rapor | ReportLab PDF (Türkçe karakter destekli) |
| Test | pytest + Vitest + React Testing Library |

Tüm özellikler tek web arayüzünde ve tek port üzerinden sunulur; harici API veya çalışma anında canlı internet verisi kullanılmaz.

## Sayfalar

- **Dashboard:** istatistikler, kategori dağılımı, en yüksek puanlı alternatif, son analizler, şeffaflık uyarıları.
- **Yeni Karar Oluştur:** 2–5 alternatif, 7 kategori, maliyet/fayda/kalite/zaman/risk/memnuniyet/uzun vadeli fayda, bütçe, zaman sınırı ve risk toleransı; örnek demo senaryoyu yükleme.
- **Kriter ve Öncelikler:** hazır/özel kriter ekleme, düzenleme, silme, ağırlık toplamı %100 doğrulaması, otomatik ölçekleme ve pasta grafik.
- **Analiz Sonucu:** ağırlıklı puan sıralaması, kriter katkıları, bütçe aşımı ve eksik bilgi uyarıları, iki Random Forest tahmini, 10 bölümlü kurallı analiz, senaryolar ve PDF indirme.
- **What-if Senaryosu:** ağırlık/bütçe/risk toleransı/zaman sınırı değişimlerinin geçici hesaplanması; ana analiz kaydı değişmez.
- **Karşılaştırma:** radar, bar, pasta ve risk dağılım grafikleri; ham veri ve avantaj/dezavantaj tabloları.
- **Karar Geçmişi:** arama, silme, 2–5 analiz arası karşılaştırma.
- **Model Performansı:** gerçek test metrikleri, confusion matrix, classification report, feature importance, yeniden eğitim.
- **Raporlar:** her analiz için tarih ve analiz numarası taşıyan PDF raporu listesi ve indirme.

## Puanlama ve Analiz Kuralları

- Fayda kriteri: `(X - Min) / (Maks - Min)`; maliyet kriteri: `(Maks - X) / (Maks - Min)`.
- Tüm değerler eşitse normalize değer `0` alınır (sıfıra bölme yapılmaz).
- Ağırlıklar toplamı tam `%100` olmalıdır; negatif/geçersiz sayılar reddedilir.
- Bir kriterde herhangi bir alternatif için eksik değer varsa o kriter karşılaştırmadan çıkarılır, kalan aktif ağırlıklar `%100`'e yeniden normalize edilir ve açık uyarı gösterilir. Eksik değerler tahmin edilerek doldurulmaz.
- Metin analizleri **şeffaf kurallı analiz motoru** ile üretilir (`llm_connected: false`); harici LLM bağlantısı veya uydurma gerekçe yoktur.
- Random Forest tahminleri ağırlıklı puandan bağımsızdır; eğitim verisi sentetiktir ve olasılıklar kesin doğruluk/başarı garantisi değildir.

## Model ve Veri Seti

- `data/decision_training.csv`: tam kolonlar `cost, benefit, quality, time_requirement, risk_level, expected_satisfaction, long_term_benefit, budget_ratio, time_pressure, user_risk_tolerance, suitability_label, risk_label`; 650 satır, açıklanabilir kurallarla etiketlenmiş **sentetik demo verisi**.
- İki ayrı model: `suitability_rf.joblib` ve `risk_rf.joblib` (`n_estimators=120`, `max_depth=9`, `random_state=42`, `class_weight="balanced"`), joblib ile kaydedilir ve her açılışta yüklenir.
- Yeniden eğitim: arayüzdeki **Model Performansı → Modeli Yeniden Eğit** düğmesi veya komut satırından:

```bash
python ml/train.py --force
python ml/evaluate.py
```

## Testler

```powershell
$env:PYTHONIOENCODING='utf-8'; python -m pytest backend/tests -q
$env:PATH = "$PWD\.runtime\node-v22.14.0-win-x64;$env:PATH"
node .runtime\node-v22.14.0-win-x64\node_modules\npm\bin\npm-cli.js --prefix frontend run test
```

Ayrıntılı sonuçlar: `TEST_REPORT.md` · Mimari ve tasarım kararları: `PROJECT_REPORT.md`
