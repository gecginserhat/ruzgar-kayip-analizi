# Veri Kalitesi Notları

> Bu dosya `src/01_hazirlik.py` tarafından otomatik üretilir. Elle düzenlemeyin.

## 1. Kaynaklar
| Dosya | İçerik | Kayıt |
|---|---|---|
| `T1.csv` | SCADA, 10 dakikalık, 2018 | 50.530 |
| `PTF-01012018-31122018.xlsx` | EPİAŞ PTF, saatlik, 2018 (sütunlar: Tarih, Saat, PTF (TL/MWh)) | 8.760 |

Birleştirme anahtarı: SCADA zaman damgasının saat başına yuvarlanmış hali (`saat_anahtari`).
PTF ile eşleşmeyen SCADA kaydı: **0**.

## 2. Eksik zaman aralıkları
- Beklenen 10 dakikalık kayıt (365 gün × 144): **52.560**
- Mevcut kayıt: **50.530** → eksik **2.030** kayıt (**338,3 saat**, %3,9)
- Eksik blok sayısı: 32; 1 saat ve üzeri: 16
- Tekrarlanan zaman damgası: 0

En uzun eksik bloklar:

| Başlangıç | Bitiş | Kayıt | Saat |
|---|---|---|---|
| 2018-01-26 06:30:00 | 2018-01-30 14:40:00 | 625 | 104,2 |
| 2018-09-28 21:30:00 | 2018-10-02 16:30:00 | 546 | 91,0 |
| 2018-11-10 21:20:00 | 2018-11-14 12:00:00 | 520 | 86,7 |
| 2018-10-02 18:20:00 | 2018-10-03 06:30:00 | 73 | 12,2 |
| 2018-10-03 06:50:00 | 2018-10-03 14:10:00 | 44 | 7,3 |
| 2018-06-04 06:50:00 | 2018-06-04 13:10:00 | 38 | 6,3 |
| 2018-06-27 08:50:00 | 2018-06-27 14:00:00 | 31 | 5,2 |
| 2018-08-17 06:30:00 | 2018-08-17 10:10:00 | 22 | 3,7 |
| 2018-10-30 11:10:00 | 2018-10-30 14:30:00 | 20 | 3,3 |
| 2018-01-04 09:50:00 | 2018-01-04 12:40:00 | 17 | 2,8 |

**Varsayım:** Eksik aralıklar analize katılmadı (rüzgar hızı bilinmediği için teorik üretim
hesaplanamaz). Bu aralıklar SCADA iletişim kesintisi de, türbin duruşu da olabilir; bu nedenle
kayıp rakamları **alt sınır** olarak yorumlanmalıdır (bkz. Açık Sorular).

## 3. Negatif üretim
- Negatif `LV ActivePower` kaydı: **57**, en düşük değer -2,47 kW.
- Yorum: türbin dururken şebekeden çektiği iç tüketim. Üretim hesabında **0'a çekildi**
  (`uretim_kw`), ham değer `uretim_kw_ham` sütununda korundu.

## 4. Aykırı değerler (silinmedi, raporlandı)
- Fiziksel olarak imkânsız rüzgar hızı/yönü (hız <0 veya >40 m/s, yön 0–360 dışı): **0**
- Nominal gücü (3.600 kW) aşan kayıt: **2.881** (en yüksek 3.618,7 kW; nominalin
  %0,52 üstü → kısa süreli aşım, hata sayılmadı)
- Çalışan kayıtlarda, 0,5 m/s rüzgar aralıkları içinde robust z-skoru (medyan ± 3,5·MAD):
  alt aykırı **1.996**, üst aykırı **242**. Alt aykırılar kaybın kendisidir; silinmedi.
- 13 m/s ve üzeri rüzgarda üretim > 0 fakat nominalin %90'ının altında (olası kısıt/derating): **164** kayıt.

## 5. Veriden çıkarılan parametreler

### 5.1 Nominal güç
Verideki en yüksek üretim **3.618,7 kW**. 100 kW'a yuvarlanarak nominal güç **3.600 kW
(3,6 MW)** kabul edildi. Teorik güç eğrisinin tavanı da 3.600 kW olduğundan tutarlıdır.

### 5.2 Cut-in hızı
- Üretici eğrisine göre (teorik güç > 0 olan en düşük hız): **3,0 m/s**
- Gözlenen: 0,1 m/s aralıklarında medyan üretimin ≈0 eşiğini aştığı ve 6 m/s'ye kadar aşmaya devam ettiği ilk hız: **3,4 m/s**

| Rüzgar aralığı (m/s, alt sınır) | Medyan üretim (kW) | Üretimi ≈0 olan kayıt payı |
|---|---|---|
| 2,9 | 0,0 | %77 |
| 3,0 | 0,0 | %73 |
| 3,1 | 0,0 | %66 |
| 3,2 | 0,0 | %62 |
| 3,3 | 0,0 | %57 |
| 3,4 | 6,6 | %47 |
| 3,5 | 22,3 | %38 |
| 3,6 | 37,5 | %28 |
| 3,7 | 52,8 | %21 |
| 3,8 | 69,0 | %12 |
| 3,9 | 79,3 | %12 |
| 4,0 | 95,0 | %11 |

### 5.3 "Yaklaşık sıfır" üretim eşiği
Rüzgar ≥ 3,0 m/s olan kayıtlarda üretimi ≤ 0 kW olan **3.514** kayıt var. Hemen üstündeki
aralıkta kayıt sayısı çok düşüktür, yani dağılımda doğal bir boşluk vardır:

| Üretim aralığı | Kayıt |
|---|---|
| (0, 1] kW | 31 |
| (1, 5] kW | 105 |
| (5, 10] kW | 131 |
| (10, 20] kW | 290 |
| (20, 50] kW | 804 |
| (50, 100] kW | 1.211 |

(0, 1] kW aralığı, ≤0 kümesinin %1'inden az kayıt içerdiği için eşik **1 kW** seçildi.

### 5.4 Duruş tanımı
**Duruş = rüzgar hızı ≥ 3,4 m/s VE üretim ≤ 1 kW** (10 dakikalık kayıt bazında).

Gerekçe: Üretici eğrisi 3,0 m/s'de başlasa da türbin 3,0–3,4 m/s arasında
kayıtların çoğunda henüz devreye girmemiştir; bu normal devreye giriş davranışını duruş saymak duruş
saatini şişirir. Bu bölgedeki küçük açık "Düşük performans" kaybına yazıldı.

Cut-in seçiminin duruşa etkisi:

| Cut-in | Duruş saati | Duruş kaybı (MWh) |
|---|---|---|
| 3,0 m/s | 590,8 | 463,0 |
| 3,4 m/s | 400,0 | 458,2 |
| 4,0 m/s | 298,7 | 451,2 |

## 6. PTF verisi
- 8.760 saat, ortalama **231,64 TL/MWh**, en düşük 0,00, en yüksek 375,79 TL/MWh
- PTF'nin 0 TL/MWh olduğu saat: 4
- **Varsayım:** SCADA ve PTF zaman damgalarının ikisi de Türkiye yerel saatidir (UTC+3, 2016'dan beri yaz saati uygulaması yok).

## 7. Diğer varsayımlar
- **Varsayım:** `Theoretical_Power_Curve (KWh)` sütunu, adı KWh olsa da `LV ActivePower (kW)` ile aynı birimde
  (o 10 dakikanın ortalama gücü, kW) kabul edildi; enerjiye çevirirken ikisi de 6'ya ve 1000'e bölündü.
- **Varsayım:** Teorik güç eğrisi o rüzgar hızında ulaşılabilir üretimi gösterir; hava yoğunluğu, türbülans ve
  anemometre hatası düzeltmesi yapılmadı.
