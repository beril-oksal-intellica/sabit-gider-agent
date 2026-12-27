# PROGRESS: Geliştirme Günlüğü

## Yöntem
Kod, Claude sohbetinde adım adım geliştirildi: Claude dosyaları yazdı, ben projeye yerleştirip çalıştırdım.
INTENT.md, ilk dört adımdan sonra yazıldı.

## 26-27 Aralık: Yapılanlar
1. İskelet, sanal ortam, GitHub reposu.
2. `config.py`: gider listesini Excel'den okuma ve doğrulama.
3. `db.py`: SQLite tabloları ve sentetik demo verisi.
4. `tools.py`, `excel_exporter.py`: iş kuralları, 8 araç, 3 sekmeli rapor.

## Kararlar ve nedenleri
- `bitis_gunu` kaldırıldı: gecikmeyi yalnızca son gün belirliyor.
- Ay aşan ödeme penceresi eklendi: bazı faturalar ertesi ay ödeniyor.
- `donem` kullanıcıdan istenmiyor, başlangıç tarihinden hesaplanıyor.
- JSON yerine Excel: giderleri güncellemek daha kolay.
- Ödeme kanalı alanı eklendi.
- Erteleme en geç son ödeme gününe kadar: zorunlu ödeme susturulmamalı.
- `undo_record` aracı eklendi: yanlış kayıt geri alınabilmeli.
- Yıllık giderler kapsam dışı.

- Durum adları `UPCOMING` ve `DUE` oldu: `PENDING` "süreç devam ediyor" gibi anlaşılıyordu.
- Değişken giderde geçmiş yoksa tahmini tutarla karşılaştırılıyor.
- Geçmiş fatura tutarları ayrı, repoya girmeyen bir dosyadan yükleniyor.
- Bildirim: Telegram yerine Windows bildirimi + yerel sohbet sayfası (kurulumu ve demosu daha kolay).
- LLM sağlayıcısı: Gemini.

## Ters gidenler
- PowerShell, sanal ortam betiğini engelledi: `Set-ExecutionPolicy -Scope Process RemoteSigned`.
- Proje OneDrive içindeydi: kullanıcı klasörüne taşındı.
- İlk `git push` tarayıcı onayında takıldı: işlem iptal edilip tekrarlandı.

## 27 Aralık: Agent, bildirim ve sohbet sayfası
- `agent.py`: Gemini ile araç çağırma döngüsü (OpenAI uyumlu API). Terminalde denendi.
- Gemini 503 hatası verdi; model `gemini-3.5-flash-lite` olarak değiştirildi. Bağlantı testi ve sonraki denemeler başarılı.
- Denemede görüldü: kanal söylenmeyince varsayılan kullanılıyor. Agent artık bunu belirtiyor.
- Denemede görüldü: tanımsız gider (pilates) kaydedilmiyor. Yeni gider Excel'e elle ekleniyor.
- Windows bildirimi (`notify.py`) ve yerel sohbet sayfası (`web.py`) eklendi.
- Denemede görüldü: cevaplarda bazen ham Markdown ve henüz başlamamış giderler çıkıyordu. System prompt'a iki kural eklendi.
- Bildirim ve sohbet sayfası Windows'ta denendi, çalışıyor.

## 27 Aralık: Testler, değerlendirme, belgeler
- 8 kural testi (pytest) geçti.
- 25 senaryoluk değerlendirme. 1. koşu 24/25: liste sorgusu gereksiz giderleri de yazdı; prompt kuralı eklendi.
- 2. koşu 24/25: "sonra sor" denince agent tarihi kendisi seçti; kural sıkılaştırıldı.
- 3. koşu 25/25.
- README.md, AGENTS.md ve tek komutla başlatma (`run.ps1`) eklendi.
- Açık sorun: Görev Zamanlayıcı ile bildirim görünmedi; elle çalıştırınca geliyor. Sonraya bırakıldı.
- Demo videosu: ekran görüntülerinden Claude'un yazdığı betikle (Python, ffmpeg) üretildi.

## Sırada
- [ ] `run.ps1` ve Görev Zamanlayıcı komutunu dene
- [ ] Video demo, repoyu public yapma, teslim formu
