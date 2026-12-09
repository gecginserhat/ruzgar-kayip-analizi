# Rüzgar Türbini Üretim Kaybı ve Bakım Süreci Yeniden Tasarımı — İş Analizi Dokümanı

| Alan | Değer |
|---|---|
| Doküman | İş Analizi Dokümanı (BRD dahil) |
| Sürüm | 1.0 |
| Veri dönemi | 01.01.2018 – 31.12.2018 |
| Kapsam | Tek türbin (Türkiye, nominal 3,6 MW — veriden çıkarıldı) |
| Durum | Taslak — paydaş doğrulaması bekliyor |

> Bu dokümandaki tüm rakamlar `src/02_analiz.py` çıktısından (`outputs/sonuclar.json`) otomatik
> üretilmiştir. Rakam içeren her cümle kodla birebir eşleşir. Veriden gelmeyen her bilgi
> **Varsayım** olarak işaretlenmiştir.

## 1. Yönetici Özeti

**İş sorusu:** Türbin 2018'de teorik üretimin ne kadar altında kaldı, bu kaç MWh ve kaç TL kayıp,
bunun ne kadarı daha iyi bir bakım süreciyle önlenebilir?

**Cevap:**

1. **Türbin teorik üretimin %12,4 altında kaldı.** Üretici güç eğrisine göre 12.566,6 MWh
   üretmesi gerekirken 11.012,9 MWh üretti (performans oranı %87,6).
2. **Brüt kayıp 1.600,0 MWh = 360.842 TL.** Kaybın %28,6'sı duruşlardan
   (458,2 MWh, 91.279 TL), %71,4'ü türbin çalışırken eğrinin altında kalmasından
   (1.141,8 MWh, 269.563 TL) geliyor.
3. **Duruş kaybı birkaç büyük olayda yoğunlaşıyor.** 400,0 saatlik duruşun ürettiği kaybın
   %51,3'ü yalnızca 5 olaydan geliyor. En büyüğü 24.01.2018 06:10'da başlayıp 44,5 saat
   sürdü ve ortalama 9,6 m/s rüzgarda 110,6 MWh kaybettirdi.
4. **Öneri: "1 saat boyunca üretim teorik değerin %50'sinin altında" kuralıyla bakım alarmı.**
   Bu kural yılda 49 alarm üretir, 520,8 MWh kaybı alarm anında yakalar.
   4 saat içinde müdahale ve kayıpların %75'inin giderilebilmesi varsayımıyla yılda
   **280,1 MWh = 54.818 TL** kayıp önlenebilir (brüt kaybın %17,5'i).
   Varsayımlar değiştikçe bu tutar 13.173 – 92.621 TL aralığında kalır.

**Karar talebi:** S2 alarm kuralı ve TO-BE müdahale süreci için 3 aylık pilot onayı.
TO-BE'nin yıllık işletme maliyeti, önlenebilir kayıp olan 54.818 TL'yi (2018 fiyatlarıyla)
aşmamalıdır.

## 2. Proje Tanımı

### 2.1 Problem
Santral, türbinin ürettiği enerjiyi ölçüyor ancak **üretmesi gereken** enerjiyle karşılaştırmıyor.
Bu nedenle:
- Kaybın büyüklüğü (MWh ve TL) bilinmiyor; bakım kararları maliyet bilgisi olmadan veriliyor.
- Türbin durmadan eğrinin altında çalıştığında (düşük performans) hiçbir alarm oluşmuyor; bu kayıp
  brüt kaybın %71,4'ü.
- Uzun duruşlar geç fark ediliyor. Örnek: 24.01.2018 06:10 – 26.01.2018 02:40 arası 44,5 saatlik
  duruş, rüzgar yeterliyken sürdü ve tek başına duruş kaybının %24,1'ini oluşturdu.

### 2.2 Hedef
| # | Hedef | Ölçüt |
|---|---|---|
| H1 | Kaybı görünür kılmak | Aylık kayıp MWh ve TL, duruş/düşük performans ayrımıyla raporlanır |
| H2 | Kaybı erken yakalamak | S2 kuralıyla alarm; alarm→müdahale süresi ≤ 4 saat |
| H3 | Önlenebilir kaybı azaltmak | Baz senaryoda yıllık 54.818 TL (280,1 MWh) |
| H4 | Alarm yorgunluğunu sınırlamak | Kendiliğinden düzelen alarm oranı ≤ %50 |

### 2.3 Kapsam
**Kapsam içi:** Tek türbinin 2018 SCADA verisi; teorik eğriye göre kayıp hesabı; PTF ile TL'ye çevirme;
bakım alarm kuralı tasarımı; TO-BE süreç; Power BI raporu; iş gerekçesi.

**Kapsam dışı:** Diğer türbinler ve santral geneli; arıza tahmini (makine öğrenmesi); yedek parça
stok yönetimi; şebeke kısıtı (TEİAŞ talimatı) analizi — veri yok; YEKDEM/sözleşme fiyatlaması.

### 2.4 KPI'lar
| KPI | Tanım | 2018 değeri |
|---|---|---|
| Performans oranı | Gerçekleşen / teorik üretim | %87,6 |
| Kapasite faktörü | Üretim / (nominal güç × veri olan saat) | %36,3 |
| Zamana dayalı kullanılabilirlik | 1 − duruş saati / rüzgarlı saat | %94,1 |
| Brüt kayıp | Σ max(teorik − gerçek, 0) | 1.600,0 MWh |
| Kayıp TL | Σ kayıp × saatlik PTF | 360.842 TL |
| Duruş saati | Rüzgar ≥ 3,4 m/s iken üretim ≤ 1 kW olan süre | 400,0 saat |
| Alarm→müdahale süresi | Alarm anından sahaya/uzaktan müdahaleye | Ölçülmüyor (TO-BE'de yeni KPI) |
| Gereksiz alarm oranı | 1 saat içinde kendiliğinden düzelen alarm / tüm alarm | TO-BE'de izlenecek |

Not: Kapasite faktörü 8.760 saate göre hesaplandığında %34,9'dur (eksik veri saatleri üretim 0 sayılır).

### 2.5 Varsayımlar
| # | Varsayım | Etkisi | Doğrulayacak |
|---|---|---|---|
| V1 | Nominal güç 3.600 kW: verideki en yüksek üretim (3.618,7 kW) 100 kW'a yuvarlandı | KF hesabı | SCADA/BT (türbin kataloğu) |
| V2 | Teorik güç eğrisi o rüzgarda ulaşılabilir üretimi gösterir; hava yoğunluğu düzeltmesi yapılmadı | Tüm kayıp rakamları | Bakım ekibi |
| V3 | `Theoretical_Power_Curve (KWh)` sütunu aslında 10 dakikalık ortalama güçtür (kW) | Enerji çevrimi | SCADA/BT |
| V4 | Eksik 338,3 saatlik veri analize katılmadı; kayıplar **alt sınırdır** | Kayıp eksik olabilir | SCADA/BT |
| V5 | Kaybedilen enerji o saatin PTF'sinden satılabilirdi (YEKDEM/ikili anlaşma yok) | Kayıp TL | Enerji ticareti, Finans |
| V6 | SCADA ve PTF zaman damgaları Türkiye yerel saati (UTC+3) | Saat eşleşmesi | SCADA/BT |
| V7 | TO-BE'de alarmdan müdahaleye 4 saat | Önlenebilir kayıp | Bakım ekibi |
| V8 | Alarm sonrası kaybın %75'i müdahaleyle giderilebilir (kalanı parça bekleme, şebeke kısıtı vb.) | Önlenebilir kayıp | Bakım ekibi |
| V9 | Alarm kuralı yalnızca teorik güç ≥ 180 kW (nominalin %5'i) iken çalışır; düşük rüzgarda oran gürültülüdür | Alarm sayısı | Bakım ekibi |
| V10 | AS-IS süreç, tipik santral uygulamasına göre tasarlandı; paydaş görüşmeleriyle doğrulanmalı | AS-IS sorun listesi | Santral müdürü |

## 3. Paydaş Analizi ve RACI

### 3.1 Paydaş haritası
| Paydaş | İlgi | Etki | Beklenti | Endişe | Yaklaşım |
|---|---|---|---|---|---|
| Santral müdürü | Yüksek | Yüksek | Üretim ve gelir hedefinin tutması | Ek maliyet, ekip yükü | Yakından yönet; karar sahibi |
| Bakım ekibi | Yüksek | Orta | Daha az acil çağrı, net öncelik | Alarm yorgunluğu, performans baskısı | Yakından yönet; eşik tasarımına dahil et |
| Enerji ticareti | Orta | Orta | Üretim kısıtlarını erken öğrenmek | Dengesizlik maliyeti | Bilgilendir; bildirim akışına dahil et |
| Finans | Orta | Yüksek | Kaybın TL karşılığı, yatırım gerekçesi | Varsayımların sağlamlığı | Memnun tut; duyarlılık analizini paylaş |
| SCADA/BT | Orta | Yüksek | Güvenli, sürdürülebilir entegrasyon | OT ağ güvenliği, veri kalitesi | Memnun tut; teknik gereksinimleri birlikte yaz |

### 3.2 RACI
R: Sorumlu, A: Onaylayan, C: Danışılan, I: Bilgilendirilen

| Faaliyet | Santral müdürü | Bakım ekibi | Enerji ticareti | Finans | SCADA/BT |
|---|---|---|---|---|---|
| Alarm kuralı ve eşiklerin tanımı | A | R | C | I | C |
| SCADA veri akışı ve kural motoru | I | C | I | I | A/R |
| Alarm triyajı (uzaktan) | I | A/R | I | – | C |
| Sahaya müdahale ve iş emri kapanışı | I | A/R | I | – | – |
| Ticarete üretim kısıtı bildirimi | I | R | A | – | C |
| Aylık kayıp TL raporu | A | C | C | R | C |
| Pilot bütçesi onayı | A | C | – | R | C |
| Çeyreklik eşik gözden geçirme | A | R | C | I | C |

## 4. Süreçler

### 4.1 AS-IS (mevcut durum)
**Varsayım (V10):** Aşağıdaki akış, verideki izlere ve tipik santral uygulamasına göre çizildi;
santral müdürü ve bakım ekibiyle görüşerek doğrulanmalıdır.

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 30, "rankSpacing": 40}}}%%
flowchart TB
    subgraph T["Türbin / SCADA"]
        direction LR
        A1([Türbin arıza ile durur]) --> A2[SCADA trip alarmı]
        A0([Türbin çalışıyor ama<br/>eğrinin altında]) -.-> A3[İzlenmiyor]
    end
    subgraph K["Kontrol odası / Santral"]
        direction LR
        A2 --> A4{Mesai içi mi?}
        A4 -- Evet --> A5[Operatör fark eder]
        A4 -- Hayır --> A6[Ertesi gün<br/>günlük raporda görülür]
        A6 --> A5
    end
    subgraph B["Bakım ekibi"]
        direction LR
        A5 --> A7[Telefonla bakım ekibi aranır]
        A7 --> A8[Saha ziyareti planlanır]
        A8 --> A9[Arıza giderilir]
        A9 --> A10[Kayıt serbest metin,<br/>kök neden kodu yok]
    end
    subgraph F["Finans / Ticaret"]
        direction LR
        A10 -.-> A11[Kayıp TL hesaplanmaz]
        A2 -.-> A12[Ticaret ekibi duruşu<br/>geç öğrenir → dengesizlik]
    end
```

**Sorun listesi**

| # | Sorun | Kanıt (veri) | Etki |
|---|---|---|---|
| S1 | Düşük performans izlenmiyor | Brüt kaybın %71,4'ü (1.141,8 MWh) türbin çalışırken oluştu | 269.563 TL |
| S2 | Uzun duruşlar geç fark ediliyor | En büyük 5 duruş 106,5 saat sürdü, duruş kaybının %51,3'ü | 45.511 TL |
| S3 | Kayıp TL hesaplanmıyor | Bakım önceliği maliyetle sıralanamıyor | Yanlış önceliklendirme |
| S4 | Kök neden kaydı yok | Duruşların nedeni veride yok | Tekrarlayan arızalar görülmüyor |
| S5 | Ticaret ekibi duruşu geç öğreniyor | — (dengesizlik verisi yok) | Dengesizlik maliyeti riski |
| S6 | SCADA veri boşlukları izlenmiyor | 2.030 kayıt (338,3 saat) eksik | Kayıp ölçülemiyor |
| S7 | Olası güç sınırlaması fark edilmiyor | Teorik güç nominaldeyken 107,3 saat boyunca üretim ≈3.462 kW'ta sabit | 2.485 TL |

### 4.2 TO-BE (hedef durum)

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 30, "rankSpacing": 40}}}%%
flowchart TB
    subgraph T["SCADA / Kural motoru"]
        direction LR
        B1([10 dk SCADA verisi]) --> B2[Teorik güç eğrisiyle<br/>karşılaştır]
        B2 --> B3{1 saat boyunca<br/>üretim &lt; teorik × %50?}
        B3 -- Hayır --> B1
        B3 -- Evet --> B4[Alarm + tahmini<br/>kayıp TL/saat]
    end
    subgraph K["Nöbetçi mühendis"]
        direction LR
        B4 --> B5[Mobil bildirim]
        B5 --> B6{Uzaktan triyaj<br/>≤ 30 dk}
        B6 -- Uzaktan çözülür --> B7[Uzaktan reset /<br/>parametre düzeltme]
        B6 -- Saha gerekir --> B8[CMMS iş emri<br/>otomatik açılır]
    end
    subgraph B["Bakım ekibi"]
        direction LR
        B8 --> B9[Sahaya müdahale<br/>hedef ≤ 4 saat]
        B9 --> B10[Kapanış: kök neden<br/>kodu zorunlu]
        B7 --> B10
    end
    subgraph F["Ticaret / Finans"]
        direction LR
        B4 --> B11[Ticarete üretim<br/>kısıtı bildirimi]
        B10 --> B12[Aylık kayıp TL raporu<br/>Power BI]
        B12 --> B13[Çeyreklik eşik<br/>gözden geçirme]
    end
```

**AS-IS → TO-BE değişiklikleri**

| Sorun | TO-BE çözümü |
|---|---|
| S1, S2 | Teorik eğriye dayalı performans alarmı (S2: 1 saat, < %50) |
| S2 | Nöbetçi mühendise mobil bildirim, 30 dk içinde uzaktan triyaj, saha hedefi ≤ 4 saat |
| S3 | Alarm ekranında tahmini kayıp TL/saat; aylık Power BI kayıp raporu |
| S4 | İş emri kapanışında kök neden kodu zorunlu |
| S5 | Alarmda ticaret ekibine otomatik üretim kısıtı bildirimi |
| S6 | Veri boşluğu > 1 saat olunca SCADA/BT'ye ayrı alarm |
| S7 | Sabit seviyede tavan tespiti (Could) |

## 5. Veri Sözlüğü ve Kalite Notları

### 5.1 Kaynak veriler
| Alan | Kaynak | Tür | Birim | Açıklama |
|---|---|---|---|---|
| Date/Time | T1.csv | Metin → tarih-saat | "gg aa yyyy ss:dd" | 10 dakikalık zaman damgası |
| LV ActivePower (kW) | T1.csv | Ondalık | kW | Gerçekleşen aktif güç (10 dk ortalama) |
| Wind Speed (m/s) | T1.csv | Ondalık | m/s | Göbek yüksekliğinde rüzgar hızı |
| Theoretical_Power_Curve (KWh) | T1.csv | Ondalık | kW (V3) | Üretici eğrisine göre beklenen güç |
| Wind Direction (°) | T1.csv | Ondalık | derece | Rüzgar yönü |
| Tarih, Saat, PTF (TL/MWh) | EPİAŞ PTF | Tarih, metin, ondalık | TL/MWh | Gün öncesi piyasa takas fiyatı |

### 5.2 Türetilmiş alanlar (`data/processed/scada_ptf.csv`)
| Alan | Formül | Birim |
|---|---|---|
| saat_anahtari | zaman → saat başına yuvarlama | tarih-saat |
| uretim_kw | max(LV ActivePower, 0) | kW |
| uretim_mwh, teorik_mwh | kW / 6 / 1000 | MWh |
| kayip_mwh | max(teorik_kw − uretim_kw, 0) / 6 / 1000 | MWh |
| fazla_uretim_mwh | max(uretim_kw − teorik_kw, 0) / 6 / 1000 | MWh |
| kayip_tl | kayip_mwh × ptf_tl_mwh | TL |
| durum | Duruş / Çalışıyor / Devreye giriş bölgesi / Rüzgar yetersiz | metin |
| kayip_turu | Duruş / Düşük performans / Kayıp yok | metin |
| ruzgar_araligi | 1 m/s'lik aralıklar (12 m/s üstü daha geniş) | metin |

### 5.3 Veriden çıkarılan eşikler
| Parametre | Değer | Gerekçe |
|---|---|---|
| Nominal güç | 3.600 kW | En yüksek üretim 3.618,7 kW, 100 kW'a yuvarlandı; teorik eğrinin tavanıyla aynı |
| Cut-in (üretici eğrisi) | 3,0 m/s | Teorik gücün sıfırdan büyük olduğu en düşük hız |
| Cut-in (gözlenen) | 3,4 m/s | 0,1 m/s aralıklarında medyan üretimin sıfırın üstüne çıktığı ilk hız |
| "Yaklaşık sıfır" eşiği | 1 kW | Üretim dağılımında ≤ 0 kümesinden sonra doğal boşluk |
| Duruş | rüzgar ≥ 3,4 m/s ve üretim ≤ 1 kW | Rüzgar varken türbin üretmiyor |

### 5.4 Kalite bulguları
| Kontrol | Sonuç | İşlem |
|---|---|---|
| Eksik 10 dk kayıt | 2.030 (338,3 saat, %3,9) | Analiz dışı; kayıp alt sınır (V4) |
| Tekrarlanan zaman damgası | 0 | — |
| Negatif üretim | 57 kayıt (en düşük -2,47 kW) | 0'a çekildi (iç tüketim) |
| Fiziksel olarak imkânsız rüzgar hızı/yönü | 0 | — |
| Nominali aşan üretim | 2.881 kayıt (en fazla %0,52) | Normal kısa aşım; değiştirilmedi |
| Robust z ile alt aykırı (çalışırken) | 1.996 kayıt | Kaybın kendisi; silinmedi |
| PTF eşleşmeyen SCADA kaydı | 0 | — |
| PTF = 0 TL/MWh olan saat | 4 | Değiştirilmedi |

Ayrıntı: `data/processed/veri_kalite_notlari.md`.

## 6. Analiz Bulguları

### 6.1 Yıllık tablo
| Gösterge | Değer |
|---|---|
| Teorik üretim | 12.566,6 MWh |
| Gerçekleşen üretim | 11.012,9 MWh |
| Net açık (teorik − gerçek) | 1.553,7 MWh (%12,4) |
| Performans oranı | %87,6 |
| Kapasite faktörü | %36,3 |
| Brüt kayıp | 1.600,0 MWh |
| — Duruş kaybı | 458,2 MWh (%28,6) |
| — Düşük performans kaybı | 1.141,8 MWh (%71,4) |
| Teorik üstü üretim (mahsup edilmedi) | 46,3 MWh |
| Kayıp TL | 360.842 TL |
| Kaybın birim değeri | 225,53 TL/MWh (yıllık ortalama PTF: 231,64 TL/MWh) |
| Duruş saati | 400,0 saat |

Brüt kayıp − teorik üstü üretim = net açık (1.600,0 − 46,3 = 1.553,7 MWh).

**Fiyat etkisi:** Kayıp, yıllık ortalama PTF ile çarpılsaydı 368.422 TL çıkardı. Saatlik fiyatla
hesaplanan 360.842 TL'den yüksek olması, kayıpların ortalamanın biraz altındaki fiyat
saatlerinde yaşandığını gösterir. Saatlik fiyat kullanmak bu nedenle daha doğrudur.

![Aylık üretim](../outputs/charts/01_aylik_uretim.png)

![Kayıp şelalesi](../outputs/charts/02_kayip_selalesi.png)

### 6.2 Aylık tablo
| Ay | Teorik MWh | Gerçek MWh | PO | KF | Duruş kaybı MWh | Düşük perf. MWh | Kayıp TL | Duruş saati |
|---|---|---|---|---|---|---|---|---|
| Ocak | 1.175,2 | 841,7 | %71,6 | %36,8 | 222,1 | 119,0 | 61.778 | 109,7 |
| Şubat | 1.150,9 | 1.010,3 | %87,8 | %41,8 | 80,8 | 68,0 | 25.985 | 55,0 |
| Mart | 1.544,1 | 1.452,3 | %94,1 | %54,2 | 18,0 | 77,1 | 15.293 | 37,0 |
| Nisan | 685,7 | 591,5 | %86,3 | %22,9 | 26,9 | 70,1 | 17.804 | 32,3 |
| Mayıs | 712,0 | 620,6 | %87,2 | %23,2 | 6,0 | 86,4 | 16.700 | 17,7 |
| Haziran | 806,0 | 704,3 | %87,4 | %27,7 | 2,1 | 100,6 | 19.213 | 8,3 |
| Temmuz | 434,3 | 354,9 | %81,7 | %13,3 | 2,5 | 77,4 | 16.465 | 13,3 |
| Ağustos | 1.637,7 | 1.458,9 | %89,1 | %54,9 | 16,0 | 163,7 | 53.138 | 8,2 |
| Eylül | 1.035,5 | 953,0 | %92,0 | %39,7 | 1,6 | 82,8 | 27.938 | 6,0 |
| Ekim | 1.044,0 | 958,3 | %91,8 | %39,1 | 0,9 | 87,8 | 27.918 | 2,5 |
| Kasım | 1.285,7 | 1.194,9 | %92,9 | %52,4 | 7,8 | 90,5 | 29.095 | 6,3 |
| Aralık | 1.055,5 | 872,2 | %82,6 | %32,7 | 73,6 | 118,5 | 49.515 | 103,7 |

### 6.3 Pareto — aylar
Kaybın %44,6'sı üç ayda: **Ocak, Aralık, Ağustos**. Kaybın %80'ine ulaşmak için 9 ay gerekir;
yani kayıp aylara geniş yayılıyor. Duruş kaybının ay içindeki payının en yüksek olduğu aylar: Ocak (%65), Şubat (%54), Aralık (%38).

| Sıra | Ay | Kayıp MWh | Kayıp TL | Pay | Kümülatif |
|---|---|---|---|---|---|
| 1 | Ocak | 341,1 | 61.778 | %21,3 | %21,3 |
| 2 | Aralık | 192,1 | 49.515 | %12,0 | %33,3 |
| 3 | Ağustos | 179,7 | 53.138 | %11,2 | %44,6 |
| 4 | Şubat | 148,8 | 25.985 | %9,3 | %53,9 |
| 5 | Haziran | 102,7 | 19.213 | %6,4 | %60,3 |
| 6 | Kasım | 98,2 | 29.095 | %6,1 | %66,4 |
| 7 | Nisan | 96,9 | 17.804 | %6,1 | %72,5 |
| 8 | Mart | 95,1 | 15.293 | %5,9 | %78,4 |
| 9 | Mayıs | 92,4 | 16.700 | %5,8 | %84,2 |
| 10 | Ekim | 88,6 | 27.918 | %5,5 | %89,7 |
| 11 | Eylül | 84,4 | 27.938 | %5,3 | %95,0 |
| 12 | Temmuz | 79,9 | 16.465 | %5,0 | %100,0 |

![Pareto ay](../outputs/charts/03_pareto_ay.png)

### 6.4 Pareto — rüzgar hızı aralıkları
Kaybın %49,7'si üç aralıkta: **10-11 m/s, 9-10 m/s, 8-9 m/s**. Bu aralıklar güç eğrisinin dik bölgesidir:
küçük bir performans sapması burada büyük MWh kaybı demektir. Kaybın %80'i 7 aralıkta.

| Sıra | Rüzgar aralığı | Saat | Kayıp MWh | Pay | Kümülatif |
|---|---|---|---|---|---|
| 1 | 10-11 m/s | 533,2 | 307,5 | %19,2 | %19,2 |
| 2 | 9-10 m/s | 574,0 | 276,9 | %17,3 | %36,5 |
| 3 | 8-9 m/s | 672,8 | 210,6 | %13,2 | %49,7 |
| 4 | 11-12 m/s | 454,2 | 189,5 | %11,8 | %61,5 |
| 5 | 7-8 m/s | 780,0 | 151,4 | %9,5 | %71,0 |
| 6 | 6-7 m/s | 813,5 | 118,6 | %7,4 | %78,4 |
| 7 | 13-15 m/s | 445,8 | 91,7 | %5,7 | %84,1 |
| 8 | 12-13 m/s | 370,8 | 80,9 | %5,1 | %89,2 |
| 9 | 5-6 m/s | 690,2 | 67,8 | %4,2 | %93,4 |
| 10 | 15-20 m/s | 417,3 | 44,5 | %2,8 | %96,2 |
| 11 | 4-5 m/s | 653,0 | 39,2 | %2,5 | %98,7 |
| 12 | 3-4 m/s | 679,5 | 20,0 | %1,3 | %99,9 |
| 13 | 20-30 m/s | 45,8 | 1,4 | %0,1 | %100,0 |

![Pareto rüzgar](../outputs/charts/04_pareto_ruzgar.png)

### 6.5 Duruşlar
Yılda 582 ayrı duruş olayı var; 62 tanesi 1 saatten uzun. En büyük 5 olay
106,5 saat sürdü ve 235,0 MWh (45.511 TL) kaybettirdi — duruş kaybının %51,3'ü.

| # | Başlangıç | Bitiş | Süre (saat) | Ort. rüzgar (m/s) | Kayıp MWh | Kayıp TL |
|---|---|---|---|---|---|---|
| 1 | 24.01.2018 06:10 | 26.01.2018 02:40 | 44,5 | 9,6 | 110,6 | 19.786 |
| 2 | 04.12.2018 21:40 | 05.12.2018 13:20 | 15,7 | 9,9 | 34,2 | 9.959 |
| 3 | 25.02.2018 18:40 | 26.02.2018 10:30 | 15,8 | 8,9 | 33,5 | 5.531 |
| 4 | 16.01.2018 01:50 | 16.01.2018 10:30 | 8,7 | 14,5 | 31,2 | 5.693 |
| 5 | 14.01.2018 08:50 | 15.01.2018 06:40 | 21,8 | 7,1 | 25,6 | 4.542 |

![Güç eğrisi](../outputs/charts/05_guc_egrisi.png)

### 6.6 Olası güç sınırlaması
Teorik güç nominaldeyken üretimin 3.450–3.475 kW aralığında (medyan 3.462 kW) yığıldığı
107,3 saat var (çoğunlukla Ocak, Şubat, Mart, Kasım). Bu desen bir kontrol ayarı veya şebeke kısıtına işaret
edebilir. Etkisi küçük: 14,8 MWh, 2.485 TL. Nedeni açık soru olarak bırakıldı.

## 7. İş Gerekçesi

### 7.1 Bakım tetikleme senaryoları
Kural: **art arda 1 saat boyunca üretim < teorik × %X** (teorik ≥ 180 kW iken). Bir olay en fazla
bir alarm üretir; veri boşluğu olayı böler. "Erken yakalanan kayıp" = alarm anından olay bitene kadar
yaşanan kayıp. "Önlenebilir" = alarmdan 4 saat sonrasından itibaren yaşanan kaybın %75'i (V7, V8).

| Senaryo | Alarm/yıl | Kendiliğinden düzelen | Kapsanan kayıp MWh | Erken yakalanan MWh | Önlenebilir MWh | Önlenebilir TL | Alarm başına TL |
|---|---|---|---|---|---|---|---|
| S1 — Duruş odaklı (%10) | 48 | 20 (%42) | 444,3 | 370,5 | 170,6 | 33.231 | 692 |
| S2 — Dengeli (%50) | 49 | 22 (%45) | 594,3 | 520,8 | 280,1 | 54.818 | 1.119 |
| S3 — Hassas (%80) | 261 | 165 (%63) | 718,8 | 596,2 | 304,9 | 60.973 | 234 |

**Öneri: S2 — Dengeli (%50).** Kendiliğinden düzelen alarm oranı %50'nin altında kalan senaryolar
arasında en çok kaybı önler. S3 biraz daha fazla kayıp önler ama alarm sayısı 261'e çıkar ve bunların
%63'ü kendiliğinden düzelir; bu bakım ekibinde alarm yorgunluğu yaratır.
S1 yalnızca tam duruşları yakalar ve düşük performansı kaçırır.

![Senaryolar](../outputs/charts/06_senaryolar.png)

### 7.2 Duyarlılık analizi (S2, yıllık önlenebilir kayıp, TL)
| Müdahale süresi \ Giderme payı | %50 | %75 | %100 |
|---|---|---|---|
| 1 saat | 46.310 | 69.465 | 92.621 |
| 2 saat | 42.296 | 63.444 | 84.592 |
| 4 saat | 36.545 | **54.818** | 73.090 |
| 8 saat | 27.934 | 41.900 | 55.867 |
| 24 saat | 13.173 | 19.759 | 26.346 |

| Değişken (diğerleri bazda) | Düşük | Yüksek | Fark |
|---|---|---|---|
| Müdahale süresi (24 sa ↔ 1 sa) | 19.759 | 69.465 | 49.706 |
| Giderme başarısı (%50 ↔ %100) | 36.545 | 73.090 | 36.545 |
| Elektrik fiyatı (−%20 ↔ +%20) | 43.854 | 65.781 | 21.927 |

En hassas değişken **müdahale süresidir**: hız, başarı oranından ve fiyattan daha fazla değer üretir.
Bu yüzden TO-BE'nin ana tasarım hedefi alarm→müdahale süresidir.

![Duyarlılık](../outputs/charts/07_duyarlilik.png)

### 7.3 Maliyet ve başabaş
Pilotun maliyet verisi (yazılım, nöbet ücreti, ek ziyaret) elimizde yok; **rakam uydurulmadı**.
Bunun yerine karar kuralı: TO-BE'nin bu türbin için yıllık maliyeti baz senaryoda 54.818 TL'yi,
kötümser senaryoda 13.173 TL'yi aşmamalı. Rakamlar 2018 PTF'si (ortalama 231,64 TL/MWh)
ile hesaplandı; güncel fiyatlarla yeniden ölçeklenmelidir (bkz. Açık Sorular).

## 8. BRD — Gereksinimler

### 8.1 Fonksiyonel gereksinimler (MoSCoW)
| ID | Gereksinim | Öncelik | Kaynak sorun |
|---|---|---|---|
| FR-01 | Sistem her 10 dakikalık SCADA kaydı için teorik güç, kayıp MWh ve kayıp TL hesaplamalıdır. | Must | S3 |
| FR-02 | Sistem, teorik güç ≥ 180 kW iken art arda 1 saat boyunca üretim < teorik × %50 olduğunda alarm üretmelidir. | Must | S1, S2 |
| FR-03 | Alarm, nöbetçi mühendise mobil bildirim olarak gitmeli ve tahmini kayıp TL/saat bilgisini içermelidir. | Must | S2, S3 |
| FR-04 | Saha gerektiren alarm için CMMS'te iş emri otomatik açılmalı; kapanışta kök neden kodu zorunlu olmalıdır. | Must | S4 |
| FR-05 | Aylık kayıp raporu duruş ve düşük performans ayrımıyla, ay ve rüzgar aralığı Pareto'suyla sunulmalıdır. | Should | S3 |
| FR-06 | Alarm eşiği (%X), süre ve minimum teorik güç yetkili kullanıcı tarafından değiştirilebilmelidir. | Should | H4 |
| FR-07 | Alarm anında enerji ticareti ekibine üretim kısıtı bildirimi gönderilmelidir. | Should | S5 |
| FR-08 | 1 saati aşan SCADA veri boşluğu ayrı bir "veri" alarmı olarak SCADA/BT'ye iletilmelidir. | Should | S6 |
| FR-09 | Teorik güç nominaldeyken üretimin sabit bir seviyede tavanlanması tespit edilmelidir. | Could | S7 |
| FR-10 | Kendiliğinden düzelen alarmlar raporda ayrı işaretlenmelidir. | Could | H4 |
| FR-11 | Makine öğrenmesiyle arıza tahmini. | Won't (bu faz) | — |

### 8.2 Fonksiyonel olmayan gereksinimler
Değerler hedeftir (**Varsayım**) ve SCADA/BT ile doğrulanmalıdır.

| ID | Kategori | Gereksinim | Öncelik |
|---|---|---|---|
| NFR-01 | Performans | Alarm, koşulun 1 saati doldurduğu andan itibaren 10 dakika içinde bildirilmelidir. | Must |
| NFR-02 | Güvenlik | Kural motoru SCADA'ya salt okunur erişmeli; OT ağı ile BT ağı arasında tek yönlü veri akışı olmalıdır. | Must |
| NFR-03 | Denetlenebilirlik | Her alarmın oluşma, görülme, müdahale ve kapanış zamanı değiştirilemez şekilde kaydedilmelidir. | Must |
| NFR-04 | Erişilebilirlik | Alarm servisi yıllık %99,5 çalışır durumda olmalıdır. | Should |
| NFR-05 | Veri saklama | 10 dakikalık ham veri en az 5 yıl saklanmalıdır. | Should |
| NFR-06 | Kullanılabilirlik | Bildirim mobil cihazda tek dokunuşla alarm ayrıntısına açılmalıdır. | Should |
| NFR-07 | Sürdürülebilirlik | Eşikler kodda değil yapılandırmada tutulmalıdır. | Should |

## 9. User Story'ler ve Kabul Kriterleri

**US-01 — Performans alarmı (Bakım nöbetçisi)**
*Bir bakım nöbetçisi olarak, türbin bir saat boyunca beklenenin çok altında ürettiğinde haber almak istiyorum, böylece kayıp büyümeden müdahale edebilirim.*

- **Given** teorik güç ≥ 180 kW ve rüzgar verisi kesintisiz,
  **When** art arda 6 kayıt (1 saat) boyunca üretim < teorik × %50 olursa,
  **Then** sistem tek bir alarm üretir ve 10 dakika içinde mobil bildirim gönderir.
- **Given** aynı olay sürüyor, **When** yeni 10 dakikalık kayıtlar koşulu sağlamaya devam ederse, **Then** ikinci alarm üretilmez.

**US-02 — Alarmda kayıp TL (Santral müdürü)**
*Bir santral müdürü olarak, alarmın saatlik TL maliyetini görmek istiyorum, böylece müdahale önceliğini paraya göre verebilirim.*

- **Given** bir alarm açık, **When** alarm ayrıntısını açtığımda, **Then** son 1 saatin kayıp MWh'ı ve o saatin PTF'siyle çarpılmış kayıp TL'yi görürüm.

**US-03 — İş emri ve kök neden (Bakım ekibi)**
*Bir bakım teknisyeni olarak, saha gerektiren alarm için iş emrinin otomatik açılmasını istiyorum, böylece telefonla bilgi taşımak zorunda kalmam.*

- **Given** nöbetçi alarmı "saha gerekir" olarak işaretledi, **When** işaretleme kaydedilince, **Then** CMMS'te alarm numarasına bağlı bir iş emri açılır.
- **Given** açık bir iş emri, **When** kök neden kodu seçilmeden kapatılmaya çalışılırsa, **Then** sistem kapanışı reddeder.

**US-04 — Aylık kayıp raporu (Finans)**
*Bir finans analisti olarak, aylık kayıp TL'yi duruş ve düşük performans olarak ayrılmış görmek istiyorum, böylece bütçe sapmasını açıklayabilirim.*

- **Given** ay kapanmış, **When** Power BI raporunu açtığımda, **Then** kayıp MWh ve TL ay ve tür bazında görünür ve yıllık toplam kontrol listesindeki değerle (2018 için 360.842 TL) eşleşir.

**US-05 — Ticarete bildirim (Enerji ticareti)**
*Bir enerji ticareti uzmanı olarak, türbin alarm verdiğinde haberdar olmak istiyorum, böylece gün içi piyasada pozisyonumu düzeltebilirim.*

- **Given** bir performans alarmı oluştu, **When** alarm kaydedilince, **Then** ticaret kanalına türbin, başlangıç zamanı ve tahmini eksik üretim (MW) bilgisiyle bildirim düşer.

**US-06 — Veri boşluğu alarmı (SCADA/BT)**
*Bir SCADA/BT uzmanı olarak, veri akışı kesildiğinde haber almak istiyorum, böylece kayıp ölçülemeyen süreler birikmez.*

- **Given** türbinden veri geliyor, **When** 1 saat boyunca yeni kayıt gelmezse, **Then** SCADA/BT'ye "veri boşluğu" alarmı gider ve bu süre performans alarmından ayrı raporlanır.

## 10. Riskler
| # | Risk | Olasılık | Etki | Önlem |
|---|---|---|---|---|
| R1 | Düşük performansın bir kısmı şebeke kısıtı/talimatından geliyor ve bakımla önlenemez | Orta | Yüksek | TEİAŞ talimat kayıtlarıyla eşleştir; giderme payını (V8) pilotla ölç |
| R2 | Alarm yorgunluğu: ekip alarmları görmezden gelir | Orta | Yüksek | S2 ile başla; kendiliğinden düzelen oranı aylık izle; eşik gözden geçirmesi |
| R3 | Eksik veri (338,3 saat) gerçek duruşları gizliyor | Orta | Orta | Veri boşluğu alarmı (FR-08); eksik aralıkları bakım kayıtlarıyla karşılaştır |
| R4 | Teorik eğri türbinin bugünkü durumunu yansıtmıyor (kanat aşınması, yoğunluk) | Orta | Orta | Yıllık güç eğrisi doğrulaması; IEC 61400-12 tipi ölçüm |
| R5 | OT ağına erişim siber risk yaratır | Düşük | Yüksek | Salt okunur, tek yönlü veri akışı (NFR-02) |
| R6 | 2018 fiyatlarıyla hesaplanan değer bugünkü kararı yanlış yönlendirir | Yüksek | Orta | Güncel PTF ile yeniden hesapla (kod parametrik) |
| R7 | Bakım ekibi süreci performans denetimi olarak algılar | Orta | Orta | Eşik tasarımına ekibi dahil et; hedefleri ekip düzeyinde koy |

## 11. Açık Sorular
| # | Soru | Kime |
|---|---|---|
| AS1 | Mevcut durumda alarmdan müdahaleye ortalama süre nedir? (TO-BE kazancını kesinleştirir) | Bakım ekibi |
| AS2 | Eksik 338,3 saat SCADA iletişim kesintisi mi, türbin duruşu mu? | SCADA/BT |
| AS3 | Türbin YEKDEM kapsamında mı? Kayıp TL için doğru birim fiyat PTF mi, YEKDEM fiyatı mı? | Enerji ticareti, Finans |
| AS4 | ≈3.462 kW'taki sabit tavanın nedeni nedir (ayar, kısıt, sıcaklık derating)? | Bakım ekibi, SCADA/BT |
| AS5 | 24.01.2018 06:10 – 26.01.2018 02:40 arasındaki 44,5 saatlik duruşun nedeni ve neden bu kadar sürdüğü nedir? | Bakım ekibi |
| AS6 | Bakım kayıtları (CMMS) ve TEİAŞ talimat kayıtları analize açılabilir mi? | Santral müdürü |
| AS7 | Nöbet sistemi, uzaktan reset yetkisi ve saha ulaşım süresi için maliyet verileri nelerdir? | Finans, Bakım ekibi |
| AS8 | Türbin modeli ve resmi nominal gücü nedir? (V1 doğrulaması) | SCADA/BT |

## 12. Sonraki Adımlar
| # | Adım | Sorumlu | Çıktı |
|---|---|---|---|
| 1 | AS-IS doğrulama görüşmeleri (santral müdürü, bakım ekibi) | İş analisti | Doğrulanmış AS-IS, AS1 ve AS5 yanıtları |
| 2 | Bakım ve talimat kayıtlarının alınması | Santral müdürü | AS6; duruşların nedene göre sınıflanması |
| 3 | Güncel PTF ile yeniden hesaplama | İş analisti | Güncel TL değerleri |
| 4 | S2 kuralının 3 aylık gölge modda çalıştırılması (alarm üret, aksiyon alma) | SCADA/BT, Bakım ekibi | Gerçek gereksiz alarm oranı |
| 5 | Pilot: mobil bildirim + iş emri + 4 saat müdahale hedefi | Bakım ekibi | Ölçülmüş müdahale süresi ve giderme payı (V7, V8) |
| 6 | Pilot sonrası iş gerekçesinin güncellenmesi ve yaygınlaştırma kararı | Santral müdürü, Finans | Yatırım kararı |
