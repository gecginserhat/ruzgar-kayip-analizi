# Power BI Kontrol Listesi

Bu rakamlar `src/02_analiz.py` çıktısından (`outputs/sonuclar.json`) otomatik üretilmiştir.
Tüm dilimleyiciler temizken Power BI kartları bu değerleri göstermelidir.
Power BI'ın yuvarlaması nedeniyle son basamakta ±1 fark kabul edilebilir; daha büyük fark varsa
Power Query adımlarını ve eşikleri (`Esikler` sorgusu) kontrol edin.

## Yıllık kartlar

| ✓ | Ölçü | Beklenen | Nerede |
|---|---|---|---|
| ☐ | Üretim MWh | **11.012,9** | Sayfa 1 kart |
| ☐ | Teorik MWh | **12.566,6** | Sayfa 1 kart |
| ☐ | Net Açık MWh | **1.553,7** | Ölçü (kart eklenirse) |
| ☐ | Performans Oranı | **%87,6** | Sayfa 1 kart |
| ☐ | Kapasite Faktörü | **%36,3** | Sayfa 1 kart |
| ☐ | Kullanılabilirlik | **%94,1** | Sayfa 1 kart |
| ☐ | Kayıp MWh | **1.600,0** | Sayfa 1 kart |
| ☐ | Kayıp TL | **360.842** | Sayfa 1 kart |
| ☐ | Duruş Kaybı MWh | **458,2** | Sayfa 2 kart |
| ☐ | Düşük Performans Kaybı MWh | **1.141,8** | Sayfa 2 kart |
| ☐ | Duruş Kaybı TL | **91.279** | Ölçü |
| ☐ | Düşük Performans Kaybı TL | **269.563** | Ölçü |
| ☐ | Kayıp Birim Değeri (TL/MWh) | **225,53** | Sayfa 2 kart |
| ☐ | Teorik Üstü Üretim MWh | **46,3** | Ölçü |
| ☐ | Duruş Saati | **400,0** | Sayfa 3 kart |
| ☐ | Rüzgarlı Saat | **6.835,3** | Ölçü |
| ☐ | Veri Saati | **8.421,7** | Ölçü |
| ☐ | Alarm Sayısı | **49** | Sayfa 3 kart |
| ☐ | Kendiliğinden Düzelen Alarm | **22** | Sayfa 3 kart |
| ☐ | Erken Yakalanan Kayıp MWh | **520,8** | Ölçü |
| ☐ | Önlenebilir Kayıp TL (Baz) | **54.818** | Sayfa 3 kart |
| ☐ | Ortalama PTF (TL/MWh) | **231,64** | Ölçü |

## Aylık tablo (Sayfa 1 ve 2)

| Ay | Üretim MWh | Teorik MWh | Performans Oranı | Kayıp MWh | Kayıp TL | Duruş Saati |
|---|---|---|---|---|---|---|
| Ocak | 841,7 | 1.175,2 | %71,6 | 341,1 | 61.778 | 109,7 |
| Şubat | 1.010,3 | 1.150,9 | %87,8 | 148,8 | 25.985 | 55,0 |
| Mart | 1.452,3 | 1.544,1 | %94,1 | 95,1 | 15.293 | 37,0 |
| Nisan | 591,5 | 685,7 | %86,3 | 96,9 | 17.804 | 32,3 |
| Mayıs | 620,6 | 712,0 | %87,2 | 92,4 | 16.700 | 17,7 |
| Haziran | 704,3 | 806,0 | %87,4 | 102,7 | 19.213 | 8,3 |
| Temmuz | 354,9 | 434,3 | %81,7 | 79,9 | 16.465 | 13,3 |
| Ağustos | 1.458,9 | 1.637,7 | %89,1 | 179,7 | 53.138 | 8,2 |
| Eylül | 953,0 | 1.035,5 | %92,0 | 84,4 | 27.938 | 6,0 |
| Ekim | 958,3 | 1.044,0 | %91,8 | 88,6 | 27.918 | 2,5 |
| Kasım | 1.194,9 | 1.285,7 | %92,9 | 98,2 | 29.095 | 6,3 |
| Aralık | 872,2 | 1.055,5 | %82,6 | 192,1 | 49.515 | 103,7 |

## Satır sayıları (Power Query sonrası)

| ✓ | Tablo | Beklenen satır |
|---|---|---|
| ☐ | Scada | 50.530 |
| ☐ | PTF | 8.760 |
| ☐ | Alarm | 49 |
| ☐ | Scada'da PTF'si boş satır | 0 |

## Sık hatalar
- **Üretim MWh beklenenden yüksekse:** `UretimKw` yerine `UretimKwHam` toplanıyor olabilir (negatifler 0'a çekilmemiş).
- **Duruş Saati farklıysa:** `Esikler[CutInMs]` = 3,4 ve `Esikler[SifirEsikKW]` = 1 olmalı; karşılaştırma `>=` ve `<=`.
- **Kayıp TL boş veya düşükse:** PTF birleştirmesinde `SaatAnahtari` dakikası sıfırlanmamış olabilir.
- **Aylar alfabetik sıralıysa:** `AyAdi` → Sütuna göre sırala → `AyNo`.
