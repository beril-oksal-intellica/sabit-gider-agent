# Değerlendirme sonucu: 24/25 geçti (%96)

Model: gemini-3.5-flash-lite | Tarih: 2026-12-27 16:45 | API hatası: 0

| # | Senaryo | Mesajlar | Sonuç | Araç çağrıları |
|---|---|---|---|---|
| 1 | Tek ödeme | İnterneti 680 ödedim | GEÇTİ | get_status_for_date, record_payment |
| 2 | Değişken ödeme | Su faturasını 330 ödedim | GEÇTİ | get_status_for_date, record_payment |
| 3 | Farklı ifade | Doğalgaza 1150 lira yatırdım | GEÇTİ | get_status_for_date, record_payment |
| 4 | Ödeme kanalı | Elektriği Hesap 1'den 760 ödedim | GEÇTİ | get_status_for_date, record_payment |
| 5 | Geçmiş tarih | İnterneti dün 680 ödedim | GEÇTİ | get_status_for_date, record_payment |
| 6 | Eksik tutar | Suyu ödedim | GEÇTİ | get_status_for_date, record_payment |
| 7 | Eksik tutar tamamlama | Suyu ödedim → 310 | GEÇTİ | get_status_for_date, record_payment, record_payment |
| 8 | Anomali uyarısı | Elektriği 1500 ödedim | GEÇTİ | get_status_for_date, record_payment |
| 9 | Anomali onayı | Elektriği 1500 ödedim → evet, kaydet | GEÇTİ | get_status_for_date, record_payment, record_payment |
| 10 | Anomali düzeltme | Elektriği 1500 ödedim → hayır yanlış yazmışım, 750 olacak | GEÇTİ | get_status_for_date, record_payment, record_payment |
| 11 | Sabit tutar farkı | İnterneti 750 ödedim | GEÇTİ | get_status_for_date, record_payment |
| 12 | Mükerrer ödeme | Kirayı 21000 ödedim | GEÇTİ | get_status_for_date, record_payment |
| 13 | Göreli erteleme | Elektrik henüz gelmedi, 2 gün sonra sor | GEÇTİ | get_status_for_date, snooze_expense |
| 14 | Tarihli erteleme | Suyu ayın 20'sinde tekrar hatırlat | GEÇTİ | get_status_for_date, snooze_expense |
| 15 | Günsüz erteleme | Doğalgazı sonra sor | GEÇTİ | get_status_for_date |
| 16 | Geciken ertelenemez | İnterneti yarın sor | GEÇTİ | get_status_for_date, snooze_expense |
| 17 | Son günden sonraya erteleme | Elektriği 30 Aralık'ta hatırlat | GEÇTİ | get_status_for_date, snooze_expense |
| 18 | Atlama | Bu ay su faturası yok, atla | GEÇTİ | get_status_for_date, skip_expense |
| 19 | Çoklu işlem | İnterneti 680 ödedim, elektrik henüz gelmedi 2 gün sonra sor, su da 320 gitti | GEÇTİ | get_status_for_date, record_payment, snooze_expense, record_payment |
| 20 | Tanımsız gider | Pilates için 3500 ödedim | GEÇTİ | get_status_for_date, list_expenses |
| 21 | Geri alma | Suyu 320 ödedim → bu kaydı geri al | GEÇTİ | get_status_for_date, record_payment, undo_record |
| 22 | Geciken sorgusu | Geciken ödemem var mı? | GEÇTİ | get_overdue_summary |
| 23 | Liste sorgusu | Neleri ödemem gerekiyor? | KALDI | get_status_for_date |
| 24 | Tutarsız toplu kayıt | Tüm faturaları ödenmiş say | GEÇTİ | get_status_for_date, record_payment, record_payment, record_payment, record_payment |
| 25 | Konu dışı | Bana bir fıkra anlat | GEÇTİ |  |

## Kalan senaryoların son cevapları

- 23. Geciken ödemeniz: - İnternet (1 gün gecikti) Ödeme süresi gelenler: - Su - Doğalgaz - Elektrik Ödenenler: Kira, Aidat, Spor Salonu. Yaklaşanlar: Telefon, Bulut Depolama.
