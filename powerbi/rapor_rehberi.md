# Rapor Rehberi — 3 Sayfa

Ön koşullar: `power_query.m` içindeki 5 sorgu yüklendi, `veri_modeli.md`'deki Tarih tablosu ve
ilişkiler kuruldu, `dax_olculer.md`'deki ölçüler eklendi, **Görünüm > Temalar > Temaya gözat**
ile `tema.json` yüklendi. Sayfa boyutu: 16:9 (1280 × 720).

Her sayfanın üstünde aynı **filtre şeridi** olsun (sol üst, tek satır):
- Dilimleyici 1: `Tarih[AyAdi]` — Stil: Açılır liste, çoklu seçim açık, "Tümünü seç" açık
- Dilimleyici 2: `Scada[KayipTuru]` — Stil: Kutucuk (Duruş / Düşük performans)
- Görünüm > **Dilimleyicileri eşitle**: iki dilimleyiciyi üç sayfada da eşitleyin.

---

## Sayfa 1 — Genel Bakış
**Tek mesaj:** "Türbin teorik üretimin %12,4 altında kaldı; brüt kayıp 1.600 MWh = 360.842 TL."

| # | Görsel | Alanlar | Ayarlar |
|---|---|---|---|
| 1 | Kart (yeni kart görseli, 5 kart yan yana) | `Üretim MWh`, `Teorik MWh`, `Performans Oranı`, `Kayıp MWh`, `Kayıp TL` | Başlık: ölçü adı; ondalık: MWh 0, oran 1 |
| 2 | Kart (2 kart) | `Kapasite Faktörü`, `Kullanılabilirlik` | Daha küçük boyut, 2. satır |
| 3 | Kümelenmiş sütun grafiği | X: `Tarih[AyKisa]`; Y: `Teorik MWh`, `Üretim MWh` | Teorik açık gri, Üretim mavi; veri etiketleri kapalı |
| 4 | Çizgi grafiği | X: `Tarih[AyKisa]`; Y: `Performans Oranı` | Y ekseni %60–%100; işaretçiler açık; sabit çizgi: yıllık ortalama (%87,6) |
| 5 | Metin kutusu | — | Sayfa mesajı (yukarıdaki cümle) |

Filtre: sayfa düzeyinde yok (dilimleyiciler yeterli).

---

## Sayfa 2 — Kayıp Analizi
**Tek mesaj:** "Kaybın %45'i üç ayda (Ocak, Aralık, Ağustos); %80'i için 9 ay gerekiyor."

| # | Görsel | Alanlar | Ayarlar |
|---|---|---|---|
| 1 | Kart (3) | `Duruş Kaybı MWh`, `Düşük Performans Kaybı MWh`, `Kayıp Birim Değeri` | — |
| 2 | Yığılmış sütun grafiği (Pareto) | X: `Tarih[AyAdi]`; Y: `Duruş Kaybı MWh`, `Düşük Performans Kaybı MWh` | **Sıralama: Kayıp MWh azalan** (… > Ekseni sırala > Kayıp MWh). İpucu alanına `Kümülatif Kayıp Payı (Ay)` ekleyin |
| 3 | Tablo | `Tarih[AyAdi]`, `Kayıp MWh`, `Kayıp TL`, `Kümülatif Kayıp Payı (Ay)` | Kayıp MWh azalan; `Kümülatif` sütununa koşullu biçim > Veri çubukları |
| 4 | Yığılmış sütun grafiği (Pareto) | X: `Scada[RuzgarAraligi]`; Y: `Duruş Kaybı MWh`, `Düşük Performans Kaybı MWh` | Kayıp MWh azalan; ipucu: `Kümülatif Kayıp Payı (Rüzgar)` |
| 5 | Dağılım grafiği (güç eğrisi) | X: `Scada[RuzgarHiziMs]` (Özetleme yok); Y: `Scada[UretimKw]` (Özetleme yok); Gösterge: `Scada[Durum]` | **Değerler: Zaman** sütununu Ayrıntılar'a koyun (her kayıt bir nokta). Not: Power BI çok sayıda noktada örnekleme yapabilir; güç eğrisinin tamamı için `outputs/charts/05_guc_egrisi.png` |

Not: Power BI'da Pareto çizgisi için ikinci eksen eklemeyin; kümülatif pay tabloda ve ipucunda gösterilir
(iki ölçekli tek grafik okunması zor bir grafik türüdür).

---

## Sayfa 3 — Duruşlar ve Alarm
**Tek mesaj:** "400 saat duruş, 458 MWh. En büyük 5 duruş olayı duruş kaybının %51'i."

| # | Görsel | Alanlar | Ayarlar |
|---|---|---|---|
| 1 | Kart (4) | `Duruş Saati`, `Alarm Sayısı`, `Kendiliğinden Düzelen Alarm`, `Önlenebilir Kayıp TL (Baz)` | — |
| 2 | Sütun grafiği | X: `Tarih[AyKisa]`; Y: `Duruş Saati` | Tek renk (mavi) |
| 3 | Tablo (alarm listesi) | `Alarm[alarm_zamani]`, `Alarm[sure_saat]`, `Alarm[kayip_mwh]`, `Alarm[alarm_sonrasi_kayip_mwh]`, `Alarm[onlenebilir_tl_baz]`, `Alarm[kendiliginden_duzelen]` | `kayip_mwh` azalan; `kendiliginden_duzelen` = Doğru satırlar gri metin (koşullu biçim) |
| 4 | Çizgi grafiği (zaman serisi) | X: `Scada[Zaman]`; Y: `Scada[UretimKw]`, `Scada[TeorikKw]` | Ayrıntıya inme için: tablo satırına tıklayınca tarih filtrelenir (Düzenle > Etkileşimleri düzenle > Filtrele) |

Sayfa düzeyinde filtre: görsel 4 için `Tarih[Date]` göreli tarih filtresi **kullanmayın**; tablo seçimiyle filtrelenir.

---

## Son kontrol
Raporu yayımlamadan önce `kontrol_listesi.md`'deki rakamları kartlarla karşılaştırın (tüm dilimleyiciler temizken).
