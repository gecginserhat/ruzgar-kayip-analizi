"""
Adım 4 ve 7 — İş analizi dokümanı (md), README.md ve LinkedIn taslağı.
Tüm rakamlar outputs/sonuclar.json'dan gelir.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ortak import KOK, SONUC_JSON, ek_duzelt, tr, yuzde, json_oku  # noqa: E402

S = json_oku(SONUC_JSON)
E, K, Q, P = S["esikler"], S["kpi"], S["kalite"], S["parametreler"]
PO, DO, TV = S["pareto_ozet"], S["durus_olaylari"], S["tavan"]
ON = S["onerilen"]
SC = {s["kod"]: s for s in S["senaryolar"]}
DOCS = KOK / "docs"
DOCS.mkdir(exist_ok=True)

# Sık kullanılan biçimlenmiş değerler
f = {
    "teorik": tr(K["teorik_mwh"], 1), "uretim": tr(K["uretim_mwh"], 1),
    "net": tr(K["net_acik_mwh"], 1), "net_oran": yuzde(K["net_acik_oran"]),
    "pr": yuzde(K["performans_orani"]), "kf": yuzde(K["kapasite_faktoru"]),
    "kf8760": yuzde(K["kapasite_faktoru_8760"]),
    "kayip": tr(K["kayip_mwh"], 1), "kayip_tl": tr(K["kayip_tl"]),
    "durus_mwh": tr(K["durus_kaybi_mwh"], 1), "durus_tl": tr(K["durus_kaybi_tl"]),
    "dusuk_mwh": tr(K["dusuk_perf_kaybi_mwh"], 1), "dusuk_tl": tr(K["dusuk_perf_kaybi_tl"]),
    "durus_pay": yuzde(K["durus_pay"]), "dusuk_pay": yuzde(K["dusuk_perf_pay"]),
    "durus_saat": tr(K["durus_saat"], 1), "kullan": yuzde(K["kullanilabilirlik"]),
    "fazla": tr(K["fazla_uretim_mwh"], 1), "birim": tr(K["kayip_birim_deger"], 2),
    "ptf_ort": tr(K["ptf_ort"], 2), "kayip_tl_ort": tr(K["kayip_tl_ort_fiyat"]),
    "nominal": tr(E["nominal_kw"]), "nominal_mw": tr(E["nominal_mw"], 1),
    "maks": tr(E["maks_uretim_kw"], 1),
    "cutin": tr(E["cutin_gozlenen_ms"], 1), "cutin_t": tr(E["cutin_teorik_ms"], 1),
    "sifir": tr(E["sifir_uretim_esigi_kw"]),
    "eksik_kayit": tr(Q["eksik_kayit"]), "eksik_saat": tr(Q["eksik_saat"], 1),
    "eksik_oran": yuzde(Q["eksik_oran"]), "negatif": tr(Q["negatif_kayit"]),
    "on_kod": S["onerilen_senaryo"], "on_ad": ON["ad"], "on_esik": tr(ON["esik"] * 100),
    "on_alarm": tr(ON["alarm"]), "on_kend": tr(ON["kendiliginden_duzelen"]),
    "on_kend_oran": yuzde(ON["kendiliginden_duzelen_oran"], 0),
    "on_erken": tr(ON["erken_yakalanan_mwh"], 1), "on_erken_tl": tr(ON["erken_yakalanan_tl"]),
    "on_erken_pay": yuzde(ON["erken_yakalanan_pay"]),
    "on_onl_mwh": tr(ON["onlenebilir_mwh"], 1), "on_onl_tl": tr(ON["onlenebilir_tl"]),
    "on_onl_pay": yuzde(ON["onlenebilir_pay"]), "on_alarm_basi": tr(ON["alarm_basi_onlenebilir_tl"]),
    "R": tr(P["baz_mudahale_saat"]), "basari": yuzde(P["baz_basari"], 0),
    "min_teorik": tr(P["alarm_min_teorik_kw"]), "min_teorik_pay": yuzde(P["alarm_min_teorik_pay"], 0),
    "dmin": tr(S["duyarlilik_min_tl"]), "dmaks": tr(S["duyarlilik_maks_tl"]),
    "ay3": ", ".join(PO["ay_ilk3"]), "ay3_pay": yuzde(PO["ay_ilk3_pay"]), "ay80": tr(PO["ay_80_icin_n"]),
    "rz3": ", ".join(PO["ruzgar_ilk3"]), "rz3_pay": yuzde(PO["ruzgar_ilk3_pay"]), "rz80": tr(PO["ruzgar_80_icin_n"]),
    "do_n": tr(DO["olay_sayisi"]), "do_1s": tr(DO["olay_1saat_ustu"]),
    "do5_mwh": tr(DO["en_buyuk5_mwh"], 1), "do5_tl": tr(DO["en_buyuk5_tl"]),
    "do5_pay": yuzde(DO["en_buyuk5_pay"]), "do5_saat": tr(DO["en_buyuk5_saat"], 1),
    "tv_med": tr(TV["medyan_kw"]), "tv_saat": tr(TV["saat"], 1), "tv_mwh": tr(TV["kayip_mwh"], 1),
    "tv_tl": tr(TV["kayip_tl"]), "tv_aylar": ", ".join(TV["aylar"]),
    "tv_alt": tr(TV["aralik_alt_kw"]), "tv_ust": tr(TV["aralik_ust_kw"]),
}
d1 = DO["en_buyuk5"][0]
yuksek_durus_aylar = ", ".join(f"{a['ay']} ({yuzde(a['durus_kaybi_mwh'] / a['kayip_mwh'], 0)})"
                              for a in sorted(S["aylik"], key=lambda a: -a["durus_kaybi_mwh"] / a["kayip_mwh"])[:3])
f.update({"d1_bas": d1["baslangic"], "d1_bit": d1["bitis"], "d1_saat": tr(d1["sure_saat"], 1),
          "d1_mwh": tr(d1["kayip_mwh"], 1), "d1_tl": tr(d1["kayip_tl"]), "d1_rz": tr(d1["ort_ruzgar"], 1),
          "d1_pay": yuzde(d1["kayip_mwh"] / K["durus_kaybi_mwh"])})

# ----------------------------------------------------------------------------
# Tablolar
# ----------------------------------------------------------------------------
aylik_tablo = "\n".join(
    f"| {a['ay']} | {tr(a['teorik_mwh'], 1)} | {tr(a['uretim_mwh'], 1)} | {yuzde(a['performans_orani'])} | "
    f"{yuzde(a['kapasite_faktoru'])} | {tr(a['durus_kaybi_mwh'], 1)} | {tr(a['dusuk_perf_kaybi_mwh'], 1)} | "
    f"{tr(a['kayip_tl'])} | {tr(a['durus_saat'], 1)} |" for a in S["aylik"])
pareto_ay_tablo = "\n".join(
    f"| {i + 1} | {r['etiket']} | {tr(r['kayip_mwh'], 1)} | {tr(r['kayip_tl'])} | {yuzde(r['pay'])} | {yuzde(r['kumulatif_pay'])} |"
    for i, r in enumerate(S["pareto_ay"]))
pareto_rz_tablo = "\n".join(
    f"| {i + 1} | {r['etiket']} | {tr(r['saat'], 1)} | {tr(r['kayip_mwh'], 1)} | {yuzde(r['pay'])} | {yuzde(r['kumulatif_pay'])} |"
    for i, r in enumerate(S["pareto_ruzgar"]))
durus5 = "\n".join(
    f"| {i + 1} | {x['baslangic']} | {x['bitis']} | {tr(x['sure_saat'], 1)} | {tr(x['ort_ruzgar'], 1)} | "
    f"{tr(x['kayip_mwh'], 1)} | {tr(x['kayip_tl'])} |" for i, x in enumerate(DO["en_buyuk5"]))
senaryo_tablo = "\n".join(
    f"| {s['kod']} — {s['ad']} | {tr(s['alarm'])} | {tr(s['kendiliginden_duzelen'])} ({yuzde(s['kendiliginden_duzelen_oran'], 0)}) | "
    f"{tr(s['kapsanan_kayip_mwh'], 1)} | {tr(s['erken_yakalanan_mwh'], 1)} | {tr(s['onlenebilir_mwh'], 1)} | "
    f"{tr(s['onlenebilir_tl'])} | {tr(s['alarm_basi_onlenebilir_tl'])} |" for s in S["senaryolar"])
izgara = {}
for x in S["duyarlilik"]:
    izgara.setdefault(x["mudahale_saat"], {})[x["basari"]] = x["onlenebilir_tl"]
basari_s = P["basari_secenek"]
duyar_tablo = "| Müdahale süresi \\ Giderme payı | " + " | ".join(yuzde(b, 0) for b in basari_s) + " |\n"
duyar_tablo += "|---|" + "---|" * len(basari_s) + "\n"
duyar_tablo += "\n".join(
    f"| {r} saat | " + " | ".join(("**" + tr(izgara[r][b]) + "**") if (r == P['baz_mudahale_saat'] and b == P['baz_basari'])
                                  else tr(izgara[r][b]) for b in basari_s) + " |" for r in P["mudahale_secenek"])
tornado_tablo = "\n".join(
    f"| {t['degisken']} | {tr(t['dusuk_tl'])} | {tr(t['yuksek_tl'])} | {tr(t['yuksek_tl'] - t['dusuk_tl'])} |"
    for t in S["tornado"])

# ----------------------------------------------------------------------------
# Mermaid şemaları (ayrı dosyaya da yazılır: docx/pptx için PNG'ye çevrilir)
# ----------------------------------------------------------------------------
AS_IS = """%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 30, "rankSpacing": 40}}}%%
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
    end"""

TO_BE = f"""%%{{init: {{"theme": "neutral", "flowchart": {{"nodeSpacing": 30, "rankSpacing": 40}}}}}}%%
flowchart TB
    subgraph T["SCADA / Kural motoru"]
        direction LR
        B1([10 dk SCADA verisi]) --> B2[Teorik güç eğrisiyle<br/>karşılaştır]
        B2 --> B3{{1 saat boyunca<br/>üretim &lt; teorik × %{f['on_esik']}?}}
        B3 -- Hayır --> B1
        B3 -- Evet --> B4[Alarm + tahmini<br/>kayıp TL/saat]
    end
    subgraph K["Nöbetçi mühendis"]
        direction LR
        B4 --> B5[Mobil bildirim]
        B5 --> B6{{Uzaktan triyaj<br/>≤ 30 dk}}
        B6 -- Uzaktan çözülür --> B7[Uzaktan reset /<br/>parametre düzeltme]
        B6 -- Saha gerekir --> B8[CMMS iş emri<br/>otomatik açılır]
    end
    subgraph B["Bakım ekibi"]
        direction LR
        B8 --> B9[Sahaya müdahale<br/>hedef ≤ {f['R']} saat]
        B9 --> B10[Kapanış: kök neden<br/>kodu zorunlu]
        B7 --> B10
    end
    subgraph F["Ticaret / Finans"]
        direction LR
        B4 --> B11[Ticarete üretim<br/>kısıtı bildirimi]
        B10 --> B12[Aylık kayıp TL raporu<br/>Power BI]
        B12 --> B13[Çeyreklik eşik<br/>gözden geçirme]
    end"""

(DOCS / "semalar").mkdir(exist_ok=True)
(DOCS / "semalar" / "as_is.mmd").write_text(AS_IS, encoding="utf-8")
(DOCS / "semalar" / "to_be.mmd").write_text(TO_BE, encoding="utf-8")

# ----------------------------------------------------------------------------
# İŞ ANALİZİ DOKÜMANI
# ----------------------------------------------------------------------------
doc = f"""# Rüzgar Türbini Üretim Kaybı ve Bakım Süreci Yeniden Tasarımı — İş Analizi Dokümanı

| Alan | Değer |
|---|---|
| Doküman | İş Analizi Dokümanı (BRD dahil) |
| Sürüm | 1.0 |
| Veri dönemi | 01.01.2018 – 31.12.2018 |
| Kapsam | Tek türbin (Türkiye, nominal {f['nominal_mw']} MW — veriden çıkarıldı) |
| Durum | Taslak — paydaş doğrulaması bekliyor |

> Bu dokümandaki tüm rakamlar `src/02_analiz.py` çıktısından (`outputs/sonuclar.json`) otomatik
> üretilmiştir. Rakam içeren her cümle kodla birebir eşleşir. Veriden gelmeyen her bilgi
> **Varsayım** olarak işaretlenmiştir.

## 1. Yönetici Özeti

**İş sorusu:** Türbin 2018'de teorik üretimin ne kadar altında kaldı, bu kaç MWh ve kaç TL kayıp,
bunun ne kadarı daha iyi bir bakım süreciyle önlenebilir?

**Cevap:**

1. **Türbin teorik üretimin {f['net_oran']} altında kaldı.** Üretici güç eğrisine göre {f['teorik']} MWh
   üretmesi gerekirken {f['uretim']} MWh üretti (performans oranı {f['pr']}).
2. **Brüt kayıp {f['kayip']} MWh = {f['kayip_tl']} TL.** Kaybın {f['durus_pay']}'i duruşlardan
   ({f['durus_mwh']} MWh, {f['durus_tl']} TL), {f['dusuk_pay']}'i türbin çalışırken eğrinin altında kalmasından
   ({f['dusuk_mwh']} MWh, {f['dusuk_tl']} TL) geliyor.
3. **Duruş kaybı birkaç büyük olayda yoğunlaşıyor.** {f['durus_saat']} saatlik duruşun ürettiği kaybın
   {f['do5_pay']}'i yalnızca 5 olaydan geliyor. En büyüğü {f['d1_bas']}'te başlayıp {f['d1_saat']} saat
   sürdü ve ortalama {f['d1_rz']} m/s rüzgarda {f['d1_mwh']} MWh kaybettirdi.
4. **Öneri: "1 saat boyunca üretim teorik değerin %{f['on_esik']}'sinin altında" kuralıyla bakım alarmı.**
   Bu kural yılda {f['on_alarm']} alarm üretir, {f['on_erken']} MWh kaybı alarm anında yakalar.
   {f['R']} saat içinde müdahale ve kayıpların {f['basari']}'inin giderilebilmesi varsayımıyla yılda
   **{f['on_onl_mwh']} MWh = {f['on_onl_tl']} TL** kayıp önlenebilir (brüt kaybın {f['on_onl_pay']}'i).
   Varsayımlar değiştikçe bu tutar {f['dmin']} – {f['dmaks']} TL aralığında kalır.

**Karar talebi:** {f['on_kod']} alarm kuralı ve TO-BE müdahale süreci için 3 aylık pilot onayı.
TO-BE'nin yıllık işletme maliyeti, önlenebilir kayıp olan {f['on_onl_tl']} TL'yi (2018 fiyatlarıyla)
aşmamalıdır.

## 2. Proje Tanımı

### 2.1 Problem
Santral, türbinin ürettiği enerjiyi ölçüyor ancak **üretmesi gereken** enerjiyle karşılaştırmıyor.
Bu nedenle:
- Kaybın büyüklüğü (MWh ve TL) bilinmiyor; bakım kararları maliyet bilgisi olmadan veriliyor.
- Türbin durmadan eğrinin altında çalıştığında (düşük performans) hiçbir alarm oluşmuyor; bu kayıp
  brüt kaybın {f['dusuk_pay']}'i.
- Uzun duruşlar geç fark ediliyor. Örnek: {f['d1_bas']} – {f['d1_bit']} arası {f['d1_saat']} saatlik
  duruş, rüzgar yeterliyken sürdü ve tek başına duruş kaybının {f['d1_pay']}'ini oluşturdu.

### 2.2 Hedef
| # | Hedef | Ölçüt |
|---|---|---|
| H1 | Kaybı görünür kılmak | Aylık kayıp MWh ve TL, duruş/düşük performans ayrımıyla raporlanır |
| H2 | Kaybı erken yakalamak | {f['on_kod']} kuralıyla alarm; alarm→müdahale süresi ≤ {f['R']} saat |
| H3 | Önlenebilir kaybı azaltmak | Baz senaryoda yıllık {f['on_onl_tl']} TL ({f['on_onl_mwh']} MWh) |
| H4 | Alarm yorgunluğunu sınırlamak | Kendiliğinden düzelen alarm oranı ≤ %50 |

### 2.3 Kapsam
**Kapsam içi:** Tek türbinin 2018 SCADA verisi; teorik eğriye göre kayıp hesabı; PTF ile TL'ye çevirme;
bakım alarm kuralı tasarımı; TO-BE süreç; Power BI raporu; iş gerekçesi.

**Kapsam dışı:** Diğer türbinler ve santral geneli; arıza tahmini (makine öğrenmesi); yedek parça
stok yönetimi; şebeke kısıtı (TEİAŞ talimatı) analizi — veri yok; YEKDEM/sözleşme fiyatlaması.

### 2.4 KPI'lar
| KPI | Tanım | 2018 değeri |
|---|---|---|
| Performans oranı | Gerçekleşen / teorik üretim | {f['pr']} |
| Kapasite faktörü | Üretim / (nominal güç × veri olan saat) | {f['kf']} |
| Zamana dayalı kullanılabilirlik | 1 − duruş saati / rüzgarlı saat | {f['kullan']} |
| Brüt kayıp | Σ max(teorik − gerçek, 0) | {f['kayip']} MWh |
| Kayıp TL | Σ kayıp × saatlik PTF | {f['kayip_tl']} TL |
| Duruş saati | Rüzgar ≥ {f['cutin']} m/s iken üretim ≤ {f['sifir']} kW olan süre | {f['durus_saat']} saat |
| Alarm→müdahale süresi | Alarm anından sahaya/uzaktan müdahaleye | Ölçülmüyor (TO-BE'de yeni KPI) |
| Gereksiz alarm oranı | 1 saat içinde kendiliğinden düzelen alarm / tüm alarm | TO-BE'de izlenecek |

Not: Kapasite faktörü 8.760 saate göre hesaplandığında {f['kf8760']}'tür (eksik veri saatleri üretim 0 sayılır).

### 2.5 Varsayımlar
| # | Varsayım | Etkisi | Doğrulayacak |
|---|---|---|---|
| V1 | Nominal güç {f['nominal']} kW: verideki en yüksek üretim ({f['maks']} kW) 100 kW'a yuvarlandı | KF hesabı | SCADA/BT (türbin kataloğu) |
| V2 | Teorik güç eğrisi o rüzgarda ulaşılabilir üretimi gösterir; hava yoğunluğu düzeltmesi yapılmadı | Tüm kayıp rakamları | Bakım ekibi |
| V3 | `Theoretical_Power_Curve (KWh)` sütunu aslında 10 dakikalık ortalama güçtür (kW) | Enerji çevrimi | SCADA/BT |
| V4 | Eksik {f['eksik_saat']} saatlik veri analize katılmadı; kayıplar **alt sınırdır** | Kayıp eksik olabilir | SCADA/BT |
| V5 | Kaybedilen enerji o saatin PTF'sinden satılabilirdi (YEKDEM/ikili anlaşma yok) | Kayıp TL | Enerji ticareti, Finans |
| V6 | SCADA ve PTF zaman damgaları Türkiye yerel saati (UTC+3) | Saat eşleşmesi | SCADA/BT |
| V7 | TO-BE'de alarmdan müdahaleye {f['R']} saat | Önlenebilir kayıp | Bakım ekibi |
| V8 | Alarm sonrası kaybın {f['basari']}'i müdahaleyle giderilebilir (kalanı parça bekleme, şebeke kısıtı vb.) | Önlenebilir kayıp | Bakım ekibi |
| V9 | Alarm kuralı yalnızca teorik güç ≥ {f['min_teorik']} kW (nominalin {f['min_teorik_pay']}'i) iken çalışır; düşük rüzgarda oran gürültülüdür | Alarm sayısı | Bakım ekibi |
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
{AS_IS}
```

**Sorun listesi**

| # | Sorun | Kanıt (veri) | Etki |
|---|---|---|---|
| S1 | Düşük performans izlenmiyor | Brüt kaybın {f['dusuk_pay']}'i ({f['dusuk_mwh']} MWh) türbin çalışırken oluştu | {f['dusuk_tl']} TL |
| S2 | Uzun duruşlar geç fark ediliyor | En büyük 5 duruş {f['do5_saat']} saat sürdü, duruş kaybının {f['do5_pay']}'i | {f['do5_tl']} TL |
| S3 | Kayıp TL hesaplanmıyor | Bakım önceliği maliyetle sıralanamıyor | Yanlış önceliklendirme |
| S4 | Kök neden kaydı yok | Duruşların nedeni veride yok | Tekrarlayan arızalar görülmüyor |
| S5 | Ticaret ekibi duruşu geç öğreniyor | — (dengesizlik verisi yok) | Dengesizlik maliyeti riski |
| S6 | SCADA veri boşlukları izlenmiyor | {f['eksik_kayit']} kayıt ({f['eksik_saat']} saat) eksik | Kayıp ölçülemiyor |
| S7 | Olası güç sınırlaması fark edilmiyor | Teorik güç nominaldeyken {f['tv_saat']} saat boyunca üretim ≈{f['tv_med']} kW'ta sabit | {f['tv_tl']} TL |

### 4.2 TO-BE (hedef durum)

```mermaid
{TO_BE}
```

**AS-IS → TO-BE değişiklikleri**

| Sorun | TO-BE çözümü |
|---|---|
| S1, S2 | Teorik eğriye dayalı performans alarmı ({f['on_kod']}: 1 saat, < %{f['on_esik']}) |
| S2 | Nöbetçi mühendise mobil bildirim, 30 dk içinde uzaktan triyaj, saha hedefi ≤ {f['R']} saat |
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
| Nominal güç | {f['nominal']} kW | En yüksek üretim {f['maks']} kW, 100 kW'a yuvarlandı; teorik eğrinin tavanıyla aynı |
| Cut-in (üretici eğrisi) | {f['cutin_t']} m/s | Teorik gücün sıfırdan büyük olduğu en düşük hız |
| Cut-in (gözlenen) | {f['cutin']} m/s | 0,1 m/s aralıklarında medyan üretimin sıfırın üstüne çıktığı ilk hız |
| "Yaklaşık sıfır" eşiği | {f['sifir']} kW | Üretim dağılımında ≤ 0 kümesinden sonra doğal boşluk |
| Duruş | rüzgar ≥ {f['cutin']} m/s ve üretim ≤ {f['sifir']} kW | Rüzgar varken türbin üretmiyor |

### 5.4 Kalite bulguları
| Kontrol | Sonuç | İşlem |
|---|---|---|
| Eksik 10 dk kayıt | {f['eksik_kayit']} ({f['eksik_saat']} saat, {f['eksik_oran']}) | Analiz dışı; kayıp alt sınır (V4) |
| Tekrarlanan zaman damgası | {tr(Q['tekrar_zaman'])} | — |
| Negatif üretim | {f['negatif']} kayıt (en düşük {tr(Q['negatif_min_kw'], 2)} kW) | 0'a çekildi (iç tüketim) |
| Fiziksel olarak imkânsız rüzgar hızı/yönü | {tr(Q['fiziksel_disi'])} | — |
| Nominali aşan üretim | {tr(Q['nominal_asan_kayit'])} kayıt (en fazla {yuzde(E['maks_uretim_kw'] / E['nominal_kw'] - 1, 2)}) | Normal kısa aşım; değiştirilmedi |
| Robust z ile alt aykırı (çalışırken) | {tr(Q['aykiri_alt'])} kayıt | Kaybın kendisi; silinmedi |
| PTF eşleşmeyen SCADA kaydı | {tr(Q['ptf_eslesmeyen_kayit'])} | — |
| PTF = 0 TL/MWh olan saat | {tr(Q['ptf_sifir_saat'])} | Değiştirilmedi |

Ayrıntı: `data/processed/veri_kalite_notlari.md`.

## 6. Analiz Bulguları

### 6.1 Yıllık tablo
| Gösterge | Değer |
|---|---|
| Teorik üretim | {f['teorik']} MWh |
| Gerçekleşen üretim | {f['uretim']} MWh |
| Net açık (teorik − gerçek) | {f['net']} MWh ({f['net_oran']}) |
| Performans oranı | {f['pr']} |
| Kapasite faktörü | {f['kf']} |
| Brüt kayıp | {f['kayip']} MWh |
| — Duruş kaybı | {f['durus_mwh']} MWh ({f['durus_pay']}) |
| — Düşük performans kaybı | {f['dusuk_mwh']} MWh ({f['dusuk_pay']}) |
| Teorik üstü üretim (mahsup edilmedi) | {f['fazla']} MWh |
| Kayıp TL | {f['kayip_tl']} TL |
| Kaybın birim değeri | {f['birim']} TL/MWh (yıllık ortalama PTF: {f['ptf_ort']} TL/MWh) |
| Duruş saati | {f['durus_saat']} saat |

Brüt kayıp − teorik üstü üretim = net açık ({f['kayip']} − {f['fazla']} = {f['net']} MWh).

**Fiyat etkisi:** Kayıp, yıllık ortalama PTF ile çarpılsaydı {f['kayip_tl_ort']} TL çıkardı. Saatlik fiyatla
hesaplanan {f['kayip_tl']} TL'den yüksek olması, kayıpların ortalamanın biraz altındaki fiyat
saatlerinde yaşandığını gösterir. Saatlik fiyat kullanmak bu nedenle daha doğrudur.

![Aylık üretim](../outputs/charts/01_aylik_uretim.png)

![Kayıp şelalesi](../outputs/charts/02_kayip_selalesi.png)

### 6.2 Aylık tablo
| Ay | Teorik MWh | Gerçek MWh | PO | KF | Duruş kaybı MWh | Düşük perf. MWh | Kayıp TL | Duruş saati |
|---|---|---|---|---|---|---|---|---|
{aylik_tablo}

### 6.3 Pareto — aylar
Kaybın {f['ay3_pay']}'i üç ayda: **{f['ay3']}**. Kaybın %80'ine ulaşmak için {f['ay80']} ay gerekir;
yani kayıp aylara geniş yayılıyor. Duruş kaybının ay içindeki payının en yüksek olduğu aylar: {yuksek_durus_aylar}.

| Sıra | Ay | Kayıp MWh | Kayıp TL | Pay | Kümülatif |
|---|---|---|---|---|---|
{pareto_ay_tablo}

![Pareto ay](../outputs/charts/03_pareto_ay.png)

### 6.4 Pareto — rüzgar hızı aralıkları
Kaybın {f['rz3_pay']}'i üç aralıkta: **{f['rz3']}**. Bu aralıklar güç eğrisinin dik bölgesidir:
küçük bir performans sapması burada büyük MWh kaybı demektir. Kaybın %80'i {f['rz80']} aralıkta.

| Sıra | Rüzgar aralığı | Saat | Kayıp MWh | Pay | Kümülatif |
|---|---|---|---|---|---|
{pareto_rz_tablo}

![Pareto rüzgar](../outputs/charts/04_pareto_ruzgar.png)

### 6.5 Duruşlar
Yılda {f['do_n']} ayrı duruş olayı var; {f['do_1s']} tanesi 1 saatten uzun. En büyük 5 olay
{f['do5_saat']} saat sürdü ve {f['do5_mwh']} MWh ({f['do5_tl']} TL) kaybettirdi — duruş kaybının {f['do5_pay']}'i.

| # | Başlangıç | Bitiş | Süre (saat) | Ort. rüzgar (m/s) | Kayıp MWh | Kayıp TL |
|---|---|---|---|---|---|---|
{durus5}

![Güç eğrisi](../outputs/charts/05_guc_egrisi.png)

### 6.6 Olası güç sınırlaması
Teorik güç nominaldeyken üretimin {f['tv_alt']}–{f['tv_ust']} kW aralığında (medyan {f['tv_med']} kW) yığıldığı
{f['tv_saat']} saat var (çoğunlukla {f['tv_aylar']}). Bu desen bir kontrol ayarı veya şebeke kısıtına işaret
edebilir. Etkisi küçük: {f['tv_mwh']} MWh, {f['tv_tl']} TL. Nedeni açık soru olarak bırakıldı.

## 7. İş Gerekçesi

### 7.1 Bakım tetikleme senaryoları
Kural: **art arda 1 saat boyunca üretim < teorik × %X** (teorik ≥ {f['min_teorik']} kW iken). Bir olay en fazla
bir alarm üretir; veri boşluğu olayı böler. "Erken yakalanan kayıp" = alarm anından olay bitene kadar
yaşanan kayıp. "Önlenebilir" = alarmdan {f['R']} saat sonrasından itibaren yaşanan kaybın {f['basari']}'i (V7, V8).

| Senaryo | Alarm/yıl | Kendiliğinden düzelen | Kapsanan kayıp MWh | Erken yakalanan MWh | Önlenebilir MWh | Önlenebilir TL | Alarm başına TL |
|---|---|---|---|---|---|---|---|
{senaryo_tablo}

**Öneri: {f['on_kod']} — {f['on_ad']}.** Kendiliğinden düzelen alarm oranı %50'nin altında kalan senaryolar
arasında en çok kaybı önler. S3 biraz daha fazla kayıp önler ama alarm sayısı {tr(SC['S3']['alarm'])}'e çıkar ve bunların
{yuzde(SC['S3']['kendiliginden_duzelen_oran'], 0)}'i kendiliğinden düzelir; bu bakım ekibinde alarm yorgunluğu yaratır.
S1 yalnızca tam duruşları yakalar ve düşük performansı kaçırır.

![Senaryolar](../outputs/charts/06_senaryolar.png)

### 7.2 Duyarlılık analizi ({f['on_kod']}, yıllık önlenebilir kayıp, TL)
{duyar_tablo}

| Değişken (diğerleri bazda) | Düşük | Yüksek | Fark |
|---|---|---|---|
{tornado_tablo}

En hassas değişken **müdahale süresidir**: hız, başarı oranından ve fiyattan daha fazla değer üretir.
Bu yüzden TO-BE'nin ana tasarım hedefi alarm→müdahale süresidir.

![Duyarlılık](../outputs/charts/07_duyarlilik.png)

### 7.3 Maliyet ve başabaş
Pilotun maliyet verisi (yazılım, nöbet ücreti, ek ziyaret) elimizde yok; **rakam uydurulmadı**.
Bunun yerine karar kuralı: TO-BE'nin bu türbin için yıllık maliyeti baz senaryoda {f['on_onl_tl']} TL'yi,
kötümser senaryoda {f['dmin']} TL'yi aşmamalı. Rakamlar 2018 PTF'si (ortalama {f['ptf_ort']} TL/MWh)
ile hesaplandı; güncel fiyatlarla yeniden ölçeklenmelidir (bkz. Açık Sorular).

## 8. BRD — Gereksinimler

### 8.1 Fonksiyonel gereksinimler (MoSCoW)
| ID | Gereksinim | Öncelik | Kaynak sorun |
|---|---|---|---|
| FR-01 | Sistem her 10 dakikalık SCADA kaydı için teorik güç, kayıp MWh ve kayıp TL hesaplamalıdır. | Must | S3 |
| FR-02 | Sistem, teorik güç ≥ {f['min_teorik']} kW iken art arda 1 saat boyunca üretim < teorik × %{f['on_esik']} olduğunda alarm üretmelidir. | Must | S1, S2 |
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

- **Given** teorik güç ≥ {f['min_teorik']} kW ve rüzgar verisi kesintisiz,
  **When** art arda 6 kayıt (1 saat) boyunca üretim < teorik × %{f['on_esik']} olursa,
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

- **Given** ay kapanmış, **When** Power BI raporunu açtığımda, **Then** kayıp MWh ve TL ay ve tür bazında görünür ve yıllık toplam kontrol listesindeki değerle (2018 için {f['kayip_tl']} TL) eşleşir.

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
| R2 | Alarm yorgunluğu: ekip alarmları görmezden gelir | Orta | Yüksek | {f['on_kod']} ile başla; kendiliğinden düzelen oranı aylık izle; eşik gözden geçirmesi |
| R3 | Eksik veri ({f['eksik_saat']} saat) gerçek duruşları gizliyor | Orta | Orta | Veri boşluğu alarmı (FR-08); eksik aralıkları bakım kayıtlarıyla karşılaştır |
| R4 | Teorik eğri türbinin bugünkü durumunu yansıtmıyor (kanat aşınması, yoğunluk) | Orta | Orta | Yıllık güç eğrisi doğrulaması; IEC 61400-12 tipi ölçüm |
| R5 | OT ağına erişim siber risk yaratır | Düşük | Yüksek | Salt okunur, tek yönlü veri akışı (NFR-02) |
| R6 | 2018 fiyatlarıyla hesaplanan değer bugünkü kararı yanlış yönlendirir | Yüksek | Orta | Güncel PTF ile yeniden hesapla (kod parametrik) |
| R7 | Bakım ekibi süreci performans denetimi olarak algılar | Orta | Orta | Eşik tasarımına ekibi dahil et; hedefleri ekip düzeyinde koy |

## 11. Açık Sorular
| # | Soru | Kime |
|---|---|---|
| AS1 | Mevcut durumda alarmdan müdahaleye ortalama süre nedir? (TO-BE kazancını kesinleştirir) | Bakım ekibi |
| AS2 | Eksik {f['eksik_saat']} saat SCADA iletişim kesintisi mi, türbin duruşu mu? | SCADA/BT |
| AS3 | Türbin YEKDEM kapsamında mı? Kayıp TL için doğru birim fiyat PTF mi, YEKDEM fiyatı mı? | Enerji ticareti, Finans |
| AS4 | ≈{f['tv_med']} kW'taki sabit tavanın nedeni nedir (ayar, kısıt, sıcaklık derating)? | Bakım ekibi, SCADA/BT |
| AS5 | {f['d1_bas']} – {f['d1_bit']} arasındaki {f['d1_saat']} saatlik duruşun nedeni ve neden bu kadar sürdüğü nedir? | Bakım ekibi |
| AS6 | Bakım kayıtları (CMMS) ve TEİAŞ talimat kayıtları analize açılabilir mi? | Santral müdürü |
| AS7 | Nöbet sistemi, uzaktan reset yetkisi ve saha ulaşım süresi için maliyet verileri nelerdir? | Finans, Bakım ekibi |
| AS8 | Türbin modeli ve resmi nominal gücü nedir? (V1 doğrulaması) | SCADA/BT |

## 12. Sonraki Adımlar
| # | Adım | Sorumlu | Çıktı |
|---|---|---|---|
| 1 | AS-IS doğrulama görüşmeleri (santral müdürü, bakım ekibi) | İş analisti | Doğrulanmış AS-IS, AS1 ve AS5 yanıtları |
| 2 | Bakım ve talimat kayıtlarının alınması | Santral müdürü | AS6; duruşların nedene göre sınıflanması |
| 3 | Güncel PTF ile yeniden hesaplama | İş analisti | Güncel TL değerleri |
| 4 | {f['on_kod']} kuralının 3 aylık gölge modda çalıştırılması (alarm üret, aksiyon alma) | SCADA/BT, Bakım ekibi | Gerçek gereksiz alarm oranı |
| 5 | Pilot: mobil bildirim + iş emri + {f['R']} saat müdahale hedefi | Bakım ekibi | Ölçülmüş müdahale süresi ve giderme payı (V7, V8) |
| 6 | Pilot sonrası iş gerekçesinin güncellenmesi ve yaygınlaştırma kararı | Santral müdürü, Finans | Yatırım kararı |
"""
(DOCS / "is_analizi_dokumani.md").write_text(ek_duzelt(doc), encoding="utf-8")

# ----------------------------------------------------------------------------
# README
# ----------------------------------------------------------------------------
readme = f"""# Rüzgar Türbini Üretim Kaybı → TL → Bakım Süreci Yeniden Tasarımı

Bir rüzgar türbininin 2018 SCADA verisini üretici güç eğrisiyle karşılaştırıp kaybı MWh ve TL olarak
ölçen, kaybı türlerine ayıran ve bakım sürecini veriyle yeniden tasarlayan uçtan uca bir iş analizi projesi.

## Problem
Türbin ne kadar ürettiğini biliyor, **ne kadar üretmesi gerektiğini** bilmiyor. İş sorusu:
*Türbin 2018'de teorik üretimin ne kadar altında kaldı, bu kaç MWh ve kaç TL kayıp, bunun ne kadarı daha iyi
bir bakım süreciyle önlenebilir?*

## Sonuç — en önemli 3 rakam
| | |
|---|---|
| **{f['net_oran']}** | Türbin teorik üretimin bu kadar altında kaldı (performans oranı {f['pr']}) |
| **{f['kayip']} MWh = {f['kayip_tl']} TL** | 2018 brüt kaybı (saatlik PTF ile); {f['durus_pay']} duruş, {f['dusuk_pay']} düşük performans |
| **{f['on_onl_tl']} TL/yıl** | Önerilen alarm kuralı ({f['on_kod']}) ve {f['R']} saatlik müdahaleyle önlenebilir kayıp (aralık {f['dmin']} – {f['dmaks']} TL) |

![Kayıp şelalesi](outputs/charts/02_kayip_selalesi.png)

## Yöntem
1. **Veri hazırlama** — 10 dakikalık SCADA verisi ile saatlik EPİAŞ PTF'si saat anahtarıyla birleştirildi.
   Nominal güç ({f['nominal']} kW), cut-in hızı ({f['cutin']} m/s) ve duruş eşiği ({f['sifir']} kW) veriden çıkarıldı.
2. **Kayıp hesabı** — Her 10 dakika için `max(teorik − gerçek, 0) / 6 / 1000` MWh; × saatlik PTF = TL.
3. **Ayrıştırma** — Duruş (rüzgar var, üretim ≈ 0) ve düşük performans (çalışıyor, eğrinin altında).
4. **Pareto** — Aylara ve rüzgar hızı aralıklarına göre.
5. **Alarm senaryoları** — "1 saat boyunca üretim < teorik × %X" kuralı üç eşikle (%10, %50, %80) simüle edildi;
   alarm sayısı, gereksiz alarm, erken yakalanan ve önlenebilir kayıp karşılaştırıldı.
6. **Duyarlılık** — Müdahale süresi, giderme payı ve fiyat.
7. **İş analizi** — Paydaş/RACI, AS-IS/TO-BE, BRD (MoSCoW), user story'ler, Power BI kiti, sunum.

## Klasör yapısı
```
ruzgar-kayip-analizi/
├── data/
│   ├── T1.csv                         # SCADA (Kaggle "Wind Turbine Scada Dataset")
│   ├── {Q['ptf_dosya']}      # EPİAŞ PTF 2018 saatlik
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
- **Varsayım:** TO-BE'de alarmdan müdahaleye {f['R']} saat; alarm sonrası kaybın {f['basari']}'i giderilebilir.
- **Varsayım:** Nominal güç, verideki en yüksek üretimden ({f['maks']} kW) {f['nominal']} kW olarak çıkarıldı.
- **Sınır:** {f['eksik_saat']} saatlik eksik SCADA verisi analiz dışı → kayıplar alt sınırdır.
- **Sınır:** Duruş nedenleri (arıza, planlı bakım, şebeke talimatı) veride yok; bakım ve talimat kayıtları olmadan
  düşük performansın ne kadarının bakımla ilgili olduğu kesinleşemez.
- **Sınır:** Tek türbin, tek yıl, 2018 fiyatları. Maliyet verisi yok; iş gerekçesi başabaş tavanı olarak verildi.

## Veri kaynakları
- SCADA: Kaggle "Wind Turbine Scada Dataset" (`T1.csv`, Türkiye'de bir türbin, 2018).
- PTF: EPİAŞ Şeffaflık Platformu, 2018 saatlik gün öncesi piyasa takas fiyatı. Veri, EPİAŞ'ın yayımladığı
  haftalık rapor ortalamaları ve 2018 yıllık ortalaması ({f['ptf_ort']} TL/MWh) ile karşılaştırılarak doğrulandı.
"""
(KOK / "README.md").write_text(ek_duzelt(readme), encoding="utf-8")

# ----------------------------------------------------------------------------
# LinkedIn (≈150 kelime)
# ----------------------------------------------------------------------------
linkedin = f"""Bir rüzgar türbini 2018'de ne kadar para kaybetti?

Kaggle'daki Türkiye'den bir türbinin 10 dakikalık SCADA verisini üretici güç eğrisiyle karşılaştırdım ve
EPİAŞ saatlik PTF'siyle TL'ye çevirdim. Her 10 dakikada teorik ve gerçek üretim arasındaki farkı
o saatin fiyatıyla çarptım; duruşları ve düşük performansı ayrı ayrı izledim.

Bulgular:
🔹 Türbin teorik üretimin {f['net_oran']} altında kaldı.
🔹 Brüt kayıp {f['kayip']} MWh = {f['kayip_tl']} TL. Kaybın {f['dusuk_pay']}'i türbin dururken değil, çalışırken oluştu.
🔹 Duruş kaybının {f['do5_pay']}'i yalnızca 5 olaydan geliyor.

Sonra soruyu bakım sürecine çevirdim: "1 saat boyunca üretim beklenenin %{f['on_esik']}'sinin altındaysa alarm ver"
kuralı yılda {f['on_alarm']} alarm üretiyor ve {f['R']} saatlik müdahaleyle yılda yaklaşık {f['on_onl_tl']} TL kaybı önleyebilir.
En hassas değişken ise müdahale süresi.

Projede AS-IS/TO-BE süreçleri, RACI, MoSCoW önceliklendirilmiş gereksinimler, kabul kriterli user story'ler,
Power BI kiti ve Python analizi var.

Endüstri mühendisliği bakışıyla en sevdiğim kısım: rakamı süreç kararına bağlamak.

Sizce bakım önceliği neye göre verilmeli: arıza sayısına mı, kaybın TL karşılığına mı?

#İşAnalizi #VeriAnalizi #RüzgarEnerjisi #PowerBI #Python
"""
(DOCS / "linkedin.md").write_text(ek_duzelt(linkedin), encoding="utf-8")
kelime = len(re.findall(r"\b[\wçğıöşüÇĞİÖŞÜ'%.,]+\b", linkedin.split("#İşAnalizi")[0]))
print("Dokümanlar yazıldı. LinkedIn kelime sayısı (etiketsiz):", kelime)
