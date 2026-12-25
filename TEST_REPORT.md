# KARAR PUSULASI — Test Raporu

Tarih: 24.12.2026 · Ortam: Windows, Python 3.12, Node.js v22.14.0 (proje içi `.runtime`), FastAPI + React/Vite.

## 1. Genel Sonuç

| Test katmanı | Komut | Sonuç |
| --- | --- | --- |
| Backend (pytest) | `python -m pytest backend/tests -q` | **25 passed**, 0 failed (2 zararsız kütüphane deprecation uyarısı) |
| Frontend (Vitest / RTL) | `$env:PATH="$PWD\.runtime\node-v22.14.0-win-x64;$env:PATH"` + `node .runtime\...\npm-cli.js --prefix frontend run test` | **10 passed**, 0 failed |
| Frontend üretim derlemesi | `node .../npm-cli.js --prefix frontend run build` | **tsc -b + vite build başarılı** (2186 modül, 0 hata) |
| Canlı uçtan uca API kontrolü | `python run.py --no-browser` + HTTP istekleri | **tüm uç noktalar 200/201**, PDF `%PDF-1.4`, SPA `/` 200 |

Toplam: **35 otomatik test geçti**.

## 2. Backend Testleri (25)

`backend/tests/test_algorithms.py` (10)
- `test_weights_sum_100_valid` — ağırlık toplamı %100 kabul edilir.
- `test_weights_sum_90_rejected` — %90 reddedilir, analiz başlatılmaz.
- `test_two_alternatives_ranked_highest_first` — 2 alternatif doğru sıralanır.
- `test_five_alternatives_accepted_six_rejected` — 5 kabul, 6 ret.
- `test_missing_cost_detected_and_criterion_excluded_not_fabricated` — eksik maliyet kriteri çıkarılır, uydurma değer üretilmez.
- `test_identical_values_no_division_by_zero` — eşit değerlerde sıfıra bölme yok.
- `test_negative_cost_rejected` — negatif maliyet reddedilir.
- `test_budget_exceedance_reported` — bütçe aşımı tutarı ve oranı doğru hesaplanır.
- `test_missing_budget_and_risk_tolerance_limited` — eksik bağlam alanlarında analiz sınırlandığı belirtilir.
- `test_rule_based_analysis_uses_real_values_and_labels_llm_false` — kurallı analiz gerçek değerleri kullanır, `llm_connected=False`.

`backend/tests/test_api.py` (10)
- `test_health_and_meta`, `test_create_get_delete_sqlite_roundtrip`, `test_90_percent_weights_rejected_by_api`, `test_negative_cost_and_six_alternatives_rejected`, `test_budget_exceedance_and_rf_separate_from_weighted`, `test_missing_cost_warning_and_no_imputation`, `test_what_if_changes_risk_and_preserves_main_analysis`, `test_pdf_report_contains_real_results`, `test_compare_decisions_endpoint`, `test_ml_metrics_and_retrain_endpoint`.

`backend/tests/test_ml.py` (5)
- `test_dataset_is_reproducible_and_explainable` — 650 satır, tam 12 kolon, deterministik üretim.
- `test_models_train_and_metrics_are_real` — ≥100 ağaç, stratified bölüm, gerçek metrikler, joblib kayıt.
- `test_predictor_loads_and_predicts_probabilities` — kayıtlı model yükleme ve olasılık tahmini.
- `test_predictor_refuses_missing_data_without_imputing` — eksik bilgide `available: false`.
- (ML eğitim ve metrik doğrulaması ayrıca CLI `python ml/evaluate.py` ile kontrol edildi.)

## 3. Frontend Testleri (10 — Vitest + React Testing Library)

`frontend/tests/App.test.tsx`
1. Dashboard açılır, 4 istatistik kartı ve demo etiketi görünür.
2. Alternatif ekleme/silme (2 → 3 → 2) ve minimum 2 alternatif kısıtı çalışır.
3. Ağırlık toplamı %100 olmadığında analiz başlatma düğmesi devre dışı ve açık uyarı gösterilir.
4. Yeni karar oluşturma → analiz sonucu ekranı → kurallı motor etiketi, RF tahmin tablosu, bütçe aşımı ve PDF düğmesi doğrulanır.
5. What-if senaryosu: bağlam değişkeni değişimi, lider değişimi karşılaştırması ve ana analizin bozulmaması doğrulanır.
6. PDF indirme düğmesi gerçek indirme servisini doğru analiz kimliğiyle çağırır.
7. Karar geçmişi: listeleme, 2 analiz seçip karşılaştırma ve silme.
8. Mobil görünüm: menü açılıp Model Performansı sayfasına geçiş, confusion matrix ve yeniden eğitim düğmesi.
9. Tema değiştirme: `html.dark` sınıfı ve `localStorage['dc-theme']` kalıcılığı.
10. Kriter ve Öncelikler: özel kriter ekleme, ağırlık toplamı ihlali ve otomatik %100'e ölçekleme.

Test sırasında tespit edilip düzeltilen gerçek hatalar:
- `WhatIf.tsx` içindeki etki alanı (`useEffect`) `whatIfResult` değiştiğinde form alanlarını sıfırlıyordu; başlatma ve senaryo listeleme efektleri ayrıldı.
- `api.downloadReport` ikinci parametresi zorunluydu; varsayılan değer verilerek tek argümanla çağrılabilir hale getirildi.
- `NewDecision.tsx` ağırlık toplamı geçersizken anlık görünür uyarı ekledi.
- `run.py` içinde `Path / str + str` operatör önceliği hatası düzeltildi, Türkçe konsol çıktısı için UTF-8 yeniden yapılandırması ve npm alt süreçlerine yerel Node.js `PATH` enjeksiyonu eklendi.

## 4. Model Performansı (Gerçek Test Bölümü, 130 Satır)

| Model | Ağaç | Accuracy | Precision (weighted) | Recall (weighted) | F1 (weighted) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Uygunluk RandomForestClassifier | 120 | 0.8308 | 0.8297 | 0.8308 | 0.8278 |
| Risk RandomForestClassifier | 120 | 0.9308 | 0.9322 | 0.9308 | 0.9307 |

- Uygunluk confusion matrix: `[[32, 4, 0], [4, 31, 10], [0, 4, 45]]`
- Risk confusion matrix: `[[28, 1, 0], [4, 45, 2], [0, 2, 48]]`
- Eğitim verisi sentetiktir; metrikler bu veriye aittir ve gerçek kullanıcı kararları için garanti sunmaz.

## 5. Canlı Uygulama Doğrulaması

`python run.py --no-browser` ile tek sunucu başlatıldıktan sonra `http://127.0.0.1:8765` üzerinde doğrulandı:

| Uç nokta | Sonuç |
| --- | --- |
| `GET /api/health` | 200 `{"status":"ok","llm_connected":false}` |
| `GET /` | 200 `text/html`, dark tema ile Dashboard SPA'sı |
| `GET /api/decisions` | 200, 1 demo kayıt, `top_alternative = Alternatif A — Veri Bilimi Bootcamp (82.92)` |
| `GET /api/ml/metrics` | 200, 650 satır, accuracy 0.8308 / 0.9308 |
| `GET /api/ml/dataset/info` | 200, 650 satır × 12 kolon |
| `GET /api/decisions/1/report/pdf` | 200 `application/pdf`, 85 188 bayt, `%PDF-1.4` başlığı |
| `GET /api/meta` | 200 `llm_connected: false`, `synthetic_training_data: true` |
| `POST /api/decisions` → `POST /what-if` → `GET /compare` → `GET /scenarios` → `DELETE` | 201 / 200 / 200 / 200 / 200, ana analiz değişmedi, test kaydı temizlendi |

## 6. Tarayıcı Doğrulaması

Gerçek Chromium oturumunda `http://127.0.0.1:8765` açıldı; Dashboard açılış sayfası doğrulandı ve 9 sayfanın tamamı (Dashboard, Yeni Karar Oluştur, Kriter ve Öncelikler, Analiz Sonucu, What-if Senaryosu, Karşılaştırma, Karar Geçmişi, Raporlar, Model Performansı) gezildi. **Konsol hatası: 0.** Analiz Sonucu sayfasında demo analiz #1, RF tahminleri, bütçe aşımı ve PDF düğmesi; Model Performansı sayfasında gerçek metrikler ve confusion matrix görüntülendi.

Bilinen zararsız uyarılar: pytest 9.2 ile `anyio`/`starlette.testclient` kaynaklı `CallSpec2` ve `httpx2` deprecation uyarıları; Vite üretim derlemesinde 500 kB eşik uyarısı (tek paket ~685 kB / 187 kB gzip). Bunlar işlevselliği etkilemez.
