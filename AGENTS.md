# AGENTS.md

## Proje
Aylık sabit giderleri takip eden Türkçe agent. Ayrıntı: README.md, amaç: INTENT.md.

## Çalıştırma ve test
- Başlat: `powershell -ExecutionPolicy Bypass -File run.ps1`
- Kural testleri: `python -m pytest -q`
- Agent değerlendirmesi: `python -m eval.evaluate`
- Yayın: yerel uygulama; public GitHub deposu olarak dağıtılır.

## Kurallar
- Tarih, gecikme ve yüzde hesapları Python araçlarında yapılır, modele bırakılmaz.
- Onay gerektiren kayıt, kullanıcının sonraki mesajı olmadan yazılmaz.
- `.env`, gerçek gider dosyaları ve veritabanı commit edilmez; repoda yalnızca sentetik veri bulunur.
- System prompt veya araç değişikliğinden sonra değerlendirme tekrar çalıştırılır.
- Kütüphane kullanmadan önce güncel belgesi kontrol edilir.
- Değişiklikler PROGRESS.md'ye neden ile birlikte yazılır.
- Kullanıcı onaylamadan dosya değiştirme; önce ne yapılacağını anlat.
