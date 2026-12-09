# DAX Ölçüleri

Tüm ölçüleri **_Ölçüler** adlı boş bir tabloda toplayın (Giriş > Veri Gir > boş tablo, adı `_Ölçüler`).
Görüntüleme biçimleri tabloda verilmiştir. Eşik değerleri veriden çıkarılmıştır
(nominal güç 3.600 kW, gözlenen cut-in 3,4 m/s).

## 1. Temel üretim ölçüleri

| Ölçü | Biçim | Açıklama |
|---|---|---|
| Üretim MWh | `#,0.0` | Gerçekleşen üretim. Negatif değerler 0'a çekilmiş `UretimMWh` toplamı. |
| Teorik MWh | `#,0.0` | Üretici güç eğrisine göre o rüzgarda üretilmesi gereken enerji. |
| Net Açık MWh | `#,0.0` | Teorik − gerçekleşen. Teorik üstü üretimle mahsuplaşmış fark. |
| Performans Oranı | `0.0%` | Gerçekleşen / teorik. 1'e ne kadar yakınsa türbin eğriye o kadar sadık. |
| Kapasite Faktörü | `0.0%` | Üretim / (nominal MW × veri olan saat). Türbinin ne kadar "dolu" çalıştığı. |
| Veri Saati | `#,0.0` | Kayıt sayısı / 6. Eksik SCADA aralıkları dışarıda kalır. |

```dax
Üretim MWh = SUM ( Scada[UretimMWh] )

Teorik MWh = SUM ( Scada[TeorikMWh] )

Net Açık MWh = [Teorik MWh] - [Üretim MWh]

Performans Oranı = DIVIDE ( [Üretim MWh], [Teorik MWh] )

Nominal MW = 3.6

Veri Saati = DIVIDE ( COUNTROWS ( Scada ), 6 )

Kapasite Faktörü = DIVIDE ( [Üretim MWh], [Nominal MW] * [Veri Saati] )
```

## 2. Kayıp ölçüleri

| Ölçü | Biçim | Açıklama |
|---|---|---|
| Kayıp MWh | `#,0.0` | Brüt kayıp: her 10 dakikada teorik − gerçekleşen farkının pozitif kısmı. |
| Teorik Üstü Üretim MWh | `#,0.0` | Gerçekleşenin teoriği aştığı kayıtlardaki fazla (kayıptan mahsup edilmez). |
| Duruş Kaybı MWh | `#,0.0` | Duruş kayıtlarındaki kayıp (rüzgar ≥ cut-in, üretim ≈ 0). |
| Düşük Performans Kaybı MWh | `#,0.0` | Türbin çalışırken eğrinin altında kalmasından doğan kayıp. |
| Kayıp TL | `#,0 "TL"` | Her 10 dakikalık kayıp × o saatin PTF'si. |
| Duruş Kaybı TL / Düşük Performans Kaybı TL | `#,0 "TL"` | Kayıp TL'nin türlere ayrımı. |
| Kayıp Birim Değeri | `#,0.00` | Kayıp TL / Kayıp MWh (TL/MWh). Kaybın hangi fiyat saatlerinde yaşandığını gösterir. |
| Duruş Payı | `0.0%` | Duruş kaybının brüt kayıp içindeki payı. |

```dax
Kayıp MWh = SUM ( Scada[KayipMWh] )

Teorik Üstü Üretim MWh = SUM ( Scada[FazlaUretimMWh] )

Duruş Kaybı MWh = CALCULATE ( [Kayıp MWh], Scada[KayipTuru] = "Duruş" )

Düşük Performans Kaybı MWh = CALCULATE ( [Kayıp MWh], Scada[KayipTuru] = "Düşük performans" )

Kayıp TL = SUM ( Scada[KayipTL] )

Duruş Kaybı TL = CALCULATE ( [Kayıp TL], Scada[KayipTuru] = "Duruş" )

Düşük Performans Kaybı TL = CALCULATE ( [Kayıp TL], Scada[KayipTuru] = "Düşük performans" )

Kayıp Birim Değeri = DIVIDE ( [Kayıp TL], [Kayıp MWh] )

Duruş Payı = DIVIDE ( [Duruş Kaybı MWh], [Kayıp MWh] )
```

## 3. Duruş ve kullanılabilirlik

| Ölçü | Biçim | Açıklama |
|---|---|---|
| Duruş Saati | `#,0.0` | Duruş olarak işaretlenen kayıt sayısı / 6. |
| Rüzgarlı Saat | `#,0.0` | Rüzgarın cut-in hızına eşit/üstünde olduğu saat. |
| Kullanılabilirlik | `0.0%` | 1 − Duruş Saati / Rüzgarlı Saat (zamana dayalı). |

```dax
Duruş Saati = DIVIDE ( CALCULATE ( COUNTROWS ( Scada ), Scada[Durum] = "Duruş" ), 6 )

Rüzgarlı Saat = DIVIDE ( CALCULATE ( COUNTROWS ( Scada ), Scada[RuzgarHiziMs] >= 3.4 ), 6 )

Kullanılabilirlik = 1 - DIVIDE ( [Duruş Saati], [Rüzgarlı Saat] )
```

## 4. Pareto (kümülatif pay)

Aylara göre Pareto için (eksen: `Tarih[AyAdi]`):

```dax
Kümülatif Kayıp Payı (Ay) =
VAR Mevcut = [Kayıp MWh]
VAR Aylar = ADDCOLUMNS ( ALLSELECTED ( Tarih[AyAdi] ), "@k", [Kayıp MWh] )
VAR Kumulatif = SUMX ( FILTER ( Aylar, [@k] >= Mevcut ), [@k] )
RETURN DIVIDE ( Kumulatif, SUMX ( Aylar, [@k] ) )
```

Rüzgar aralığına göre Pareto için (eksen: `Scada[RuzgarAraligi]`):

```dax
Kümülatif Kayıp Payı (Rüzgar) =
VAR Mevcut = [Kayıp MWh]
VAR Araliklar = ADDCOLUMNS ( ALLSELECTED ( Scada[RuzgarAraligi] ), "@k", [Kayıp MWh] )
VAR Kumulatif = SUMX ( FILTER ( Araliklar, [@k] >= Mevcut ), [@k] )
RETURN DIVIDE ( Kumulatif, SUMX ( Araliklar, [@k] ) )
```

## 5. Alarm (önerilen senaryo: S2 — Dengeli (%50))

| Ölçü | Biçim | Açıklama |
|---|---|---|
| Alarm Sayısı | `#,0` | 1 saat boyunca üretim < teorik × %50 koşulunun ürettiği alarm. |
| Kendiliğinden Düzelen Alarm | `#,0` | Alarmdan sonraki 1 saat içinde biten olay (gereksiz alarm adayı). |
| Erken Yakalanan Kayıp MWh | `#,0.0` | Alarm anından sonra olay bitene kadar yaşanan kayıp. |
| Önlenebilir Kayıp TL (Baz) | `#,0 "TL"` | 4 saat müdahale süresi ve %75 giderme başarısıyla önlenebilir kayıp. |

```dax
Alarm Sayısı = COUNTROWS ( Alarm )

Kendiliğinden Düzelen Alarm = CALCULATE ( COUNTROWS ( Alarm ), Alarm[kendiliginden_duzelen] = TRUE () )

Erken Yakalanan Kayıp MWh = SUM ( Alarm[alarm_sonrasi_kayip_mwh] )

Önlenebilir Kayıp MWh (Baz) = SUM ( Alarm[onlenebilir_mwh_baz] )

Önlenebilir Kayıp TL (Baz) = SUM ( Alarm[onlenebilir_tl_baz] )

Önlenebilir Pay = DIVIDE ( [Önlenebilir Kayıp MWh (Baz)], CALCULATE ( [Kayıp MWh], ALL ( Scada ) ) )
```

## 6. Fiyat

```dax
Ortalama PTF = AVERAGE ( PTF[PTF_TL_MWh] )
```
