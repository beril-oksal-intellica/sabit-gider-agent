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

## Sırada
- [ ] Agent ve system prompt (Gemini)
- [ ] Bildirim ve sohbet sayfası
- [ ] Testler ve evaluation
- [ ] README.md, AGENTS.md, video demo, repoyu public yapma, form
