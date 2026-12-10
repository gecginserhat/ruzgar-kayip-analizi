# Rüzgar Türbini Üretim Kaybı → TL → Bakım Süreci Yeniden Tasarımı

Bir rüzgar türbininin 2018 SCADA verisini üretici güç eğrisiyle karşılaştırıp kaybı MWh ve TL olarak
ölçen, kaybı türlerine ayıran ve bakım sürecini veriyle yeniden tasarlayan uçtan uca bir iş analizi projesi.

## Problem
Türbin ne kadar ürettiğini biliyor, **ne kadar üretmesi gerektiğini** bilmiyor. İş sorusu:
*Türbin 2018'de teorik üretimin ne kadar altında kaldı, bu kaç MWh ve kaç TL kayıp, bunun ne kadarı daha iyi
bir bakım süreciyle önlenebilir?*

## Sonuç — en önemli 3 rakam
| | |
|---|---|
| **%12,4** | Türbin teorik üretimin bu kadar altında kaldı (performans oranı %87,6) |
| **1.600,0 MWh = 360.842 TL** | 2018 brüt kaybı (saatlik PTF ile); %28,6 duruş, %71,4 düşük performans |
| **54.818 TL/yıl** | Önerilen alarm kuralı (S2) ve 4 saatlik müdahaleyle önlenebilir kayıp (aralık 13.173 – 92.621 TL) |

![Kayıp şelalesi](outputs/charts/02_kayip_selalesi.png)

## Yöntem
1. **Veri hazırlama** — 10 dakikalık SCADA verisi ile saatlik EPİAŞ PTF'si saat anahtarıyla birleştirildi.
   Nominal güç (3.600 kW), cut-in hızı (3,4 m/s) ve duruş eşiği (1 kW) veriden çıkarıldı.
2. **Kayıp hesabı** — Her 10 dakika için `max(teorik − gerçek, 0) / 6 / 1000` MWh; × saatlik PTF = TL.
3. **Ayrıştırma** — Duruş (rüzgar var, üretim ≈ 0) ve düşük performans (çalışıyor, eğrinin altında).
4. **Pareto** — Aylara ve rüzgar hızı aralıklarına göre.
5. **Alarm senaryoları** — "1 saat boyunca üretim < teorik × %X" kuralı üç eşikle (%10, %50, %80) simüle edildi;
   alarm sayısı, gereksiz alarm, erken yakalanan ve önlenebilir kayıp karşılaştırıldı.
6. **Duyarlılık** — Müdahale süresi, giderme payı ve fiyat.
7. **İş analizi** — Paydaş/RACI, AS-IS/TO-BE, BRD (MoSCoW), user story'ler, Power BI kiti, sunum.
## Bakım süreci: mevcut ve önerilen
![AS-IS](docs/semalar/as_is.png)
![TO-BE](docs/semalar/to_be.png)
## Klasör yapısı
```
ruzgar-kayip-analizi/
├── data/
│   ├── T1.csv                         # SCADA (Kaggle "Wind Turbine Scada Dataset")
│   ├── PTF-01012018-31122018.xlsx      # EPİAŞ PTF 2018 saatlik
│   └── processed/
│       ├── scada_ptf.csv              # birleşik ve zenginleştirilmiş veri
│       ├── esikler.json               # veriden çıkarılan eşikler
│       └── veri_kalite_notlari.md
├── src/
│   ├── ortak.py                       # yollar, Türkçe sayı biçimi, grafik stili
│   ├── 01_hazirlik.py
│   ├── 02_analiz.py                   # → outputs/sonuclar.json (tek doğruluk kaynağı)
│   ├── 03_powerbi.py
│   ├── 04_dokumanlar.py               # BA dokümanı, README, LinkedIn
│   ├── 05_docx.py                     # BA dokümanının Word sürümü
│   ├── 06_sunum.py                    # 7 slaytlık sunum (python-pptx)
│   ├── 07_dashboard.py                # tek dosyalık HTML dashboard
│   └── 08_tutarlilik_kontrolu.py      # dosyalar arası rakam kontrolü
├── outputs/
│   ├── sonuclar.json, *.csv
│   ├── charts/*.png
│   └── dashboard.html                 # Power BI olmadan gösterilebilen yedek dashboard
├── powerbi/                           # M kodu, DAX, veri modeli, rapor rehberi, tema, kontrol listesi
└── docs/
    ├── is_analizi_dokumani.md / .docx
    ├── sunum.pptx
    └── linkedin.md
```

## Çalıştırma
```bash
pip install -r requirements.txt
python src/01_hazirlik.py
python src/02_analiz.py
python src/03_powerbi.py
python src/04_dokumanlar.py
python src/05_docx.py                 # pandoc ve mermaid-cli (mmdc) gerekir
python src/06_sunum.py
python src/07_dashboard.py
python src/08_tutarlilik_kontrolu.py
```
Tüm dokümanlar `outputs/sonuclar.json`'dan üretildiği için bir eşiği değiştirip zinciri yeniden çalıştırmak
bütün dosyaları tutarlı biçimde günceller.

## Varsayımlar ve sınırlar
- **Varsayım:** Teorik güç eğrisi ulaşılabilir üretimdir; hava yoğunluğu ve türbülans düzeltmesi yok.
- **Varsayım:** Kaybedilen enerji saatlik PTF'den satılabilirdi (YEKDEM/ikili anlaşma dikkate alınmadı).
- **Varsayım:** TO-BE'de alarmdan müdahaleye 4 saat; alarm sonrası kaybın %75'i giderilebilir.
- **Varsayım:** Nominal güç, verideki en yüksek üretimden (3.618,7 kW) 3.600 kW olarak çıkarıldı.
- **Sınır:** 338,3 saatlik eksik SCADA verisi analiz dışı → kayıplar alt sınırdır.
- **Sınır:** Duruş nedenleri (arıza, planlı bakım, şebeke talimatı) veride yok; bakım ve talimat kayıtları olmadan
  düşük performansın ne kadarının bakımla ilgili olduğu kesinleşemez.
- **Sınır:** Tek türbin, tek yıl, 2018 fiyatları. Maliyet verisi yok; iş gerekçesi başabaş tavanı olarak verildi.

## Veri kaynakları
- SCADA: Kaggle "Wind Turbine Scada Dataset" (`T1.csv`, Türkiye'de bir türbin, 2018).
- PTF: EPİAŞ Şeffaflık Platformu, 2018 saatlik gün öncesi piyasa takas fiyatı. Veri, EPİAŞ'ın yayımladığı
  haftalık rapor ortalamaları ve 2018 yıllık ortalaması (231,64 TL/MWh) ile karşılaştırılarak doğrulandı.
