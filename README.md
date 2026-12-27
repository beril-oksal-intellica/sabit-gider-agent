# Sabit Gider Takip Agentı

Düzenli aylık ödemeleri unutmamak için: günlük kontrol yapar, Windows bildirimiyle hatırlatır, Türkçe cevabını anlar ve sonucu Excel'e yazar.

## Tek komutla başlatma (Windows, Python 3.11+)

```powershell
powershell -ExecutionPolicy Bypass -File run.ps1
```

İlk çalıştırmada `.env` oluşturulur. İçine kendi Gemini API anahtarını ([Google AI Studio](https://aistudio.google.com/apikey)) yazıp komutu tekrar çalıştır. Sohbet sayfası sentetik veriyle açılır.

## Diğer komutlar (sanal ortam açıkken)

| Komut | Ne yapar |
|---|---|
| `python web.py --demo` | Sohbet sayfası, sentetik veri |
| `python notify.py --demo` | Bekleyen ödeme varsa Windows bildirimi |
| `python main.py --demo --verbose` | Terminal sohbeti, araç çağrıları görünür |
| `python -m pytest -q` | Kural testleri (API anahtarı gerekmez) |
| `python -m eval.evaluate` | 25 senaryoluk agent değerlendirmesi |

`--simulate-date 2026-12-16` ile başka bir gün denenebilir.

## Kendi giderlerinle kullanım

1. `config/giderler.example.xlsx` dosyasını `config/ornek_giderler.xlsx` adıyla kopyalayıp doldur.
2. İsteğe bağlı: `config/gecmis_tutarlar.xlsx` (ad, tutar, donem) oluşturup `python -m src.db --gecmis` çalıştır.
3. `python web.py` ile kullan. Rapor `output/` klasörüne yazılır.

Otomatik günlük kontrol (deneysel; bir Windows bilgisayarda Görev Zamanlayıcı ile bildirim görünmedi, elle 'python notify.py' çalışıyor):

```powershell
Register-ScheduledTask -TaskName SabitGider -Action (New-ScheduledTaskAction -Execute "$PWD\.venv\Scripts\pythonw.exe" -Argument "`"$PWD\notify.py`"" -WorkingDirectory "$PWD") -Trigger (New-ScheduledTaskTrigger -Daily -At 10:00) -Settings (New-ScheduledTaskSettingsSet -StartWhenAvailable)
```

## Mimari

`notify.py` (günlük kontrol) → Windows bildirimi → `web.py` (sohbet) → `agent.py` (Gemini, araç çağırma) → `tools.py` (kurallar) → SQLite → Excel raporu

Araçlar: `list_expenses`, `get_status_for_date`, `get_overdue_summary`, `record_payment`, `snooze_expense`, `skip_expense`, `undo_record`, `export_to_excel`.

Durumlar: `UPCOMING`, `DUE`, `OVERDUE`, `SNOOZED`, `PAID`, `SKIPPED`.

Neden agent: tek mesajdaki birden fazla işlemi ayrıştırır, eksik bilgiyi sorar ve uygun aracı seçer. Tarih, gecikme ve sapma hesapları ise koddadır.

## Kullanılan kurs konuları

| Alan | Konu | Nerede |
|---|---|---|
| Context | System prompt, context engineering (bugünün tarihi, araç sonuçları) | `src/agent.py` |
| Context | Hafıza: konuşma geçmişi ve ödeme geçmişi | `src/agent.py`, `src/db.py` |
| Action | Tool'lar ve agent döngüsü | `src/tools.py`, `src/agent.py` |
| Control | Harness: onay kapısı (model aynı turda kendi onayını veremez) | `src/tools.py` |
| Control | Observability: her araç çağrısı `audit_logs` tablosunda | `src/db.py` |
| Control | Evaluation (derinlemesine konu) | `eval/evaluate.py`, `tests/` |

## Ölçülmüş sonuç

Model: `gemini-3.5-flash-lite`, 25 Türkçe senaryo, sonuç veritabanı durumu ve cevaptan puanlanır.

| Ölçüm | Sonuç | Bulunan hata | Düzeltme |
|---|---|---|---|
| 1 | 24/25 | Liste sorgusunda ödenen ve başlamayan giderler de yazıldı | System prompt kuralı |
| 2 | 24/25 | "Sonra sor" denince tarihi agent seçti | Kural sıkılaştırıldı |
| 3 | 25/25 | | |

Her ölçüm tek koşudur; model aynı mesaja farklı davranabildiği için sonuç garanti değildir. Ayrıntılar: `eval/`.

## Araç seçimi ve sınırlar

- Gemini: ücretsiz kota; OpenAI uyumlu API sayesinde sağlayıcı `.env` ile değişebilir.
- SQLite + openpyxl: sunucusuz, kurulumu kolay; Excel yalnızca rapor, asıl kayıt veritabanında.
- Bildirim yalnızca Windows'ta ve bilgisayar açıkken çalışır.
- Mesajlar, gider adları ve tutarlar Gemini API'ye gönderilir. Ücretsiz katmanda Google bu veriyi ürün geliştirmede kullanabilir.
