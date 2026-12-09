"""
Adım 1 — Veri hazırlama
- T1.csv (SCADA, 10 dk) ve EPİAŞ PTF dosyasını (saatlik) okur
- Tarihleri düzeltir, saat anahtarıyla birleştirir
- Eksik zaman aralıklarını, negatif üretimi ve aykırı değerleri raporlar
- Nominal gücü, cut-in hızını ve duruş eşiğini VERİDEN belirler
Çıktılar: data/processed/scada_ptf.csv, data/processed/esikler.json,
          data/processed/veri_kalite_notlari.md
"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ortak import VERI, ISLENMIS, ESIK_JSON, AY_ADLARI, tr, yuzde, json_yaz  # noqa: E402

ISLENMIS.mkdir(parents=True, exist_ok=True)

# ----------------------------------------------------------------------------
# 1. SCADA verisi
# ----------------------------------------------------------------------------
scada_ham = pd.read_csv(VERI / "T1.csv", encoding="utf-8-sig")
beklenen_sutunlar = ["Date/Time", "LV ActivePower (kW)", "Wind Speed (m/s)",
                     "Theoretical_Power_Curve (KWh)", "Wind Direction (°)"]
assert list(scada_ham.columns) == beklenen_sutunlar, scada_ham.columns
scada = scada_ham.rename(columns={
    "Date/Time": "zaman",
    "LV ActivePower (kW)": "uretim_kw_ham",
    "Wind Speed (m/s)": "ruzgar_hizi_ms",
    "Theoretical_Power_Curve (KWh)": "teorik_kw",
    "Wind Direction (°)": "ruzgar_yonu_derece",
})
scada["zaman"] = pd.to_datetime(scada["zaman"], format="%d %m %Y %H:%M")
scada = scada.sort_values("zaman").reset_index(drop=True)

# ----------------------------------------------------------------------------
# 2. PTF verisi — sütun adlarını otomatik tanı (EPİAŞ dışa aktarımları farklı olabilir)
# ----------------------------------------------------------------------------
adaylar = sorted([p for p in VERI.iterdir()
                  if p.is_file() and re.search(r"ptf|mcp", p.name, re.I)
                  and p.suffix.lower() in (".xlsx", ".xls", ".csv")])
if not adaylar:
    sys.exit("data/ klasöründe PTF dosyası bulunamadı (adında 'PTF' geçen .xlsx/.csv).")
ptf_yol = adaylar[0]
ptf_ham = (pd.read_excel(ptf_yol) if ptf_yol.suffix.lower() != ".csv"
           else pd.read_csv(ptf_yol, sep=None, engine="python"))
print(f"PTF dosyası: {ptf_yol.name} | sütunlar: {list(ptf_ham.columns)}")


def sutun_bul(df, desenler):
    for c in df.columns:
        if any(re.search(d, str(c), re.I) for d in desenler):
            return c
    return None


c_tarih = sutun_bul(ptf_ham, [r"^tarih", r"^date"])
c_saat = sutun_bul(ptf_ham, [r"^saat", r"^hour"])
c_fiyat = sutun_bul(ptf_ham, [r"ptf.*tl", r"mcp.*tl", r"^ptf$", r"^mcp"])
assert c_tarih and c_fiyat, "Tarih veya PTF sütunu tanınamadı"


def tr_sayi(x):
    """'1.234,56' veya 1234.56 -> 1234.56"""
    if isinstance(x, (int, float, np.number)):
        return float(x)
    s = str(x).strip()
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    return float(s)


ptf = pd.DataFrame()
tarih_metin = ptf_ham[c_tarih].astype(str).str.strip()
if c_saat:
    zaman_metin = tarih_metin.str[:10] + " " + ptf_ham[c_saat].astype(str).str.strip().str[:5]
    ptf["saat_anahtari"] = pd.to_datetime(zaman_metin, dayfirst=True, format="mixed")
else:
    ptf["saat_anahtari"] = pd.to_datetime(tarih_metin, dayfirst=True, format="mixed")
ptf["ptf_tl_mwh"] = ptf_ham[c_fiyat].map(tr_sayi)
ptf = ptf[(ptf.saat_anahtari >= "2018-01-01") & (ptf.saat_anahtari < "2019-01-01")]
ptf = ptf.drop_duplicates("saat_anahtari").sort_values("saat_anahtari").reset_index(drop=True)

# ----------------------------------------------------------------------------
# 3. Veri kalitesi — SCADA
# ----------------------------------------------------------------------------
tam_izgara = pd.date_range("2018-01-01 00:00", "2018-12-31 23:50", freq="10min")
eksik = tam_izgara.difference(scada["zaman"])
tekrar = int(scada["zaman"].duplicated().sum())

# Eksik kayıtları ardışık bloklara ayır
eksik_bloklar = []
if len(eksik):
    s = pd.Series(eksik)
    grup = (s.diff() != pd.Timedelta("10min")).cumsum()
    for _, g in s.groupby(grup):
        eksik_bloklar.append({"baslangic": g.iloc[0], "bitis": g.iloc[-1] + pd.Timedelta("10min"),
                              "kayit": len(g), "saat": len(g) / 6})
eksik_bloklar = sorted(eksik_bloklar, key=lambda b: -b["kayit"])
uzun_bloklar = [b for b in eksik_bloklar if b["kayit"] >= 6]  # >= 1 saat

negatif = scada[scada.uretim_kw_ham < 0]

# ----------------------------------------------------------------------------
# 4. Veriden çıkarılan eşikler
# ----------------------------------------------------------------------------
# 4a. Nominal güç: en yüksek üretim, 100 kW'a yuvarlanır
maks_uretim = float(scada.uretim_kw_ham.max())
nominal_kw = float(round(maks_uretim / 100) * 100)
teorik_maks = float(scada.teorik_kw.max())
nominal_asan = int((scada.uretim_kw_ham > nominal_kw).sum())

# 4b. Teorik cut-in: üretici eğrisinin sıfırdan büyük olduğu en düşük rüzgar hızı
cutin_teorik = float(np.floor(scada.loc[scada.teorik_kw > 0, "ruzgar_hizi_ms"].min() * 10) / 10)

# 4c. "Yaklaşık sıfır" üretim eşiği: ≤0 kümesinden sonraki boşluk
u = scada.loc[scada.ruzgar_hizi_ms >= cutin_teorik, "uretim_kw_ham"]
sifir_ve_alti = int((u <= 0).sum())
kenarlar = [0, 1, 5, 10, 20, 50, 100]
hist = []
for a, b in zip(kenarlar[:-1], kenarlar[1:]):
    hist.append({"aralik": f"({a}, {b}] kW", "kayit": int(((u > a) & (u <= b)).sum())})
sifir_esik_kw = None
for a, b in zip(kenarlar[:-1], kenarlar[1:]):
    adet = int(((u > a) & (u <= b)).sum())
    if adet < 0.01 * sifir_ve_alti:  # ≤0 kümesinin %1'inden az kayıt → doğal boşluk
        sifir_esik_kw = float(b)
    break  # yalnızca ilk aralığa bakılır; boşluk yoksa eşik 0 kalır
if sifir_esik_kw is None:
    sifir_esik_kw = 0.0

# 4d. Gözlenen cut-in: 0,1 m/s aralıklarında medyan üretimin eşiği aştığı ve
#     sonraki tüm aralıklarda (6 m/s'ye kadar) aşmaya devam ettiği ilk hız
scada["_bin"] = (scada.ruzgar_hizi_ms // 0.1) * 0.1
medyan = scada[(scada.ruzgar_hizi_ms >= 2) & (scada.ruzgar_hizi_ms < 6)] \
    .groupby("_bin").uretim_kw_ham.median()
sifir_payi = scada[(scada.ruzgar_hizi_ms >= 2) & (scada.ruzgar_hizi_ms < 6)] \
    .groupby("_bin").uretim_kw_ham.apply(lambda s: (s <= sifir_esik_kw).mean())
cutin_gozlenen = None
binler = list(medyan.index)
for i, b in enumerate(binler):
    if (medyan.iloc[i:] > sifir_esik_kw).all():
        cutin_gozlenen = float(round(b, 1))
        break
scada = scada.drop(columns="_bin")

esikler = {
    "maks_uretim_kw": round(maks_uretim, 2),
    "nominal_kw": nominal_kw,
    "nominal_mw": nominal_kw / 1000,
    "teorik_egri_maks_kw": teorik_maks,
    "cutin_teorik_ms": cutin_teorik,
    "cutin_gozlenen_ms": cutin_gozlenen,
    "sifir_uretim_esigi_kw": sifir_esik_kw,
    "duruş_tanimi": f"rüzgar hızı ≥ {cutin_gozlenen} m/s VE üretim ≤ {sifir_esik_kw} kW",
}
json_yaz(ESIK_JSON, esikler)

# ----------------------------------------------------------------------------
# 5. Temizlik ve türetilmiş sütunlar
# ----------------------------------------------------------------------------
df = scada.copy()
df["uretim_kw"] = df.uretim_kw_ham.clip(lower=0)  # negatif = iç tüketim → 0 üretim
df["saat_anahtari"] = df.zaman.dt.floor("h")
df = df.merge(ptf, on="saat_anahtari", how="left", validate="many_to_one")
ptf_eslesmeyen = int(df.ptf_tl_mwh.isna().sum())

df["tarih"] = df.zaman.dt.date
df["ay_no"] = df.zaman.dt.month
df["ay"] = df.ay_no.map(lambda m: AY_ADLARI[m - 1])
# Kural: 10 dk kW → kWh için 6'ya böl, MWh için 1000'e böl
df["uretim_mwh"] = df.uretim_kw / 6 / 1000
df["teorik_mwh"] = df.teorik_kw / 6 / 1000

duruş = (df.ruzgar_hizi_ms >= cutin_gozlenen) & (df.uretim_kw_ham <= sifir_esik_kw)
fark_kw = df.teorik_kw - df.uretim_kw
df["kayip_mwh"] = fark_kw.clip(lower=0) / 6 / 1000
df["fazla_uretim_mwh"] = (-fark_kw).clip(lower=0) / 6 / 1000
df["kayip_turu"] = np.where(duruş, "Duruş",
                            np.where(df.kayip_mwh > 0, "Düşük performans", "Kayıp yok"))
df["durum"] = np.select(
    [duruş, df.teorik_kw <= 0, df.ruzgar_hizi_ms < cutin_gozlenen],
    ["Duruş", "Rüzgar yetersiz", "Devreye giriş bölgesi"],
    default="Çalışıyor")
df["kayip_tl"] = df.kayip_mwh * df.ptf_tl_mwh
df["uretim_tl"] = df.uretim_mwh * df.ptf_tl_mwh
df["teorik_tl"] = df.teorik_mwh * df.ptf_tl_mwh

aralik_kenar = [0, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 20, 30]
etiket = [f"{a}-{b} m/s" for a, b in zip(aralik_kenar[:-1], aralik_kenar[1:])]
df["ruzgar_araligi"] = pd.cut(df.ruzgar_hizi_ms, aralik_kenar, labels=etiket, right=False).astype(str)
df["ruzgar_araligi_sira"] = pd.cut(df.ruzgar_hizi_ms, aralik_kenar, labels=False, right=False).astype(int)

# ----------------------------------------------------------------------------
# 6. Aykırı değer taraması (çıkarılmaz, raporlanır)
# ----------------------------------------------------------------------------
fiziksel_disi = int(((df.ruzgar_hizi_ms < 0) | (df.ruzgar_hizi_ms > 40) |
                     (df.ruzgar_yonu_derece < 0) | (df.ruzgar_yonu_derece > 360)).sum())
# Çalışan kayıtlarda 0,5 m/s aralıkları içinde robust z (medyan ± 3,5·MAD)
calisan = df[df.durum == "Çalışıyor"].copy()
calisan["_b"] = (calisan.ruzgar_hizi_ms // 0.5)
med = calisan.groupby("_b").uretim_kw.transform("median")
mad = calisan.groupby("_b").uretim_kw.transform(lambda s: (s - s.median()).abs().median())
robust_z = 0.6745 * (calisan.uretim_kw - med) / mad.replace(0, np.nan)
aykiri_alt = int((robust_z < -3.5).sum())
aykiri_ust = int((robust_z > 3.5).sum())
# Sabit seviyede tavanlanmış üretim (olası kısıt/derating): yüksek rüzgarda nominalin %90'ı altı
tavan_suphesi = int(((df.ruzgar_hizi_ms >= 13) & (df.uretim_kw > sifir_esik_kw)
                     & (df.uretim_kw < 0.9 * nominal_kw)).sum())

# Duruş tanımının cut-in seçimine duyarlılığı
duyarlilik_cutin = []
for c in [cutin_teorik, cutin_gozlenen, 4.0]:
    m = (df.ruzgar_hizi_ms >= c) & (df.uretim_kw_ham <= sifir_esik_kw)
    duyarlilik_cutin.append({"cutin": c, "durus_saat": m.sum() / 6,
                             "durus_kaybi_mwh": df.loc[m, "kayip_mwh"].sum()})

# ----------------------------------------------------------------------------
# 7. Kaydet
# ----------------------------------------------------------------------------
sutunlar = ["zaman", "saat_anahtari", "tarih", "ay_no", "ay", "ruzgar_hizi_ms",
            "ruzgar_yonu_derece", "ruzgar_araligi", "ruzgar_araligi_sira",
            "uretim_kw_ham", "uretim_kw", "teorik_kw", "ptf_tl_mwh",
            "uretim_mwh", "teorik_mwh", "kayip_mwh", "fazla_uretim_mwh",
            "kayip_tl", "uretim_tl", "teorik_tl", "durum", "kayip_turu"]
df[sutunlar].to_csv(ISLENMIS / "scada_ptf.csv", index=False, encoding="utf-8",
                    date_format="%Y-%m-%d %H:%M:%S", float_format="%.6f")

kalite = {
    "scada_kayit": len(scada), "beklenen_kayit": len(tam_izgara),
    "eksik_kayit": len(eksik), "eksik_saat": len(eksik) / 6,
    "eksik_oran": len(eksik) / len(tam_izgara),
    "eksik_blok": len(eksik_bloklar), "eksik_blok_1saat_ustu": len(uzun_bloklar),
    "tekrar_zaman": tekrar, "negatif_kayit": len(negatif),
    "negatif_min_kw": float(negatif.uretim_kw_ham.min()) if len(negatif) else 0.0,
    "nominal_asan_kayit": nominal_asan,
    "fiziksel_disi": fiziksel_disi, "aykiri_alt": aykiri_alt, "aykiri_ust": aykiri_ust,
    "tavan_suphesi": tavan_suphesi,
    "ptf_saat": len(ptf), "ptf_eslesmeyen_kayit": ptf_eslesmeyen,
    "ptf_ort": float(ptf.ptf_tl_mwh.mean()), "ptf_min": float(ptf.ptf_tl_mwh.min()),
    "ptf_maks": float(ptf.ptf_tl_mwh.max()), "ptf_sifir_saat": int((ptf.ptf_tl_mwh == 0).sum()),
    "ptf_dosya": ptf_yol.name, "ptf_sutunlar": [str(c) for c in ptf_ham.columns],
    "sifir_ve_alti_kayit": sifir_ve_alti, "sifir_histogram": hist,
    "duyarlilik_cutin": duyarlilik_cutin,
    "cutin_tablosu": [{"hiz": float(round(b, 1)), "medyan_kw": float(medyan[b]), "sifir_payi": float(sifir_payi[b])}
                      for b in binler if 2.9 <= b <= 4.05],
    "uzun_bloklar": [{"baslangic": str(b["baslangic"]), "bitis": str(b["bitis"]),
                      "kayit": b["kayit"], "saat": b["saat"]} for b in uzun_bloklar[:10]],
}
json_yaz(ISLENMIS / "veri_kalite.json", kalite)

# ----------------------------------------------------------------------------
# 8. Veri kalitesi notları (markdown)
# ----------------------------------------------------------------------------
satirlar = [f"| {b['baslangic']} | {b['bitis']} | {b['kayit']} | {tr(b['saat'], 1)} |"
            for b in kalite["uzun_bloklar"]]
hist_satir = [f"| {h['aralik']} | {tr(h['kayit'])} |" for h in hist]
cutin_satir = [f"| {tr(d['cutin'], 1)} m/s | {tr(d['durus_saat'], 1)} | {tr(d['durus_kaybi_mwh'], 1)} |"
               for d in duyarlilik_cutin]
med_satir = [f"| {tr(x['hiz'], 1)} | {tr(x['medyan_kw'], 1)} | {yuzde(x['sifir_payi'], 0)} |"
             for x in kalite["cutin_tablosu"]]

notlar = f"""# Veri Kalitesi Notları

> Bu dosya `src/01_hazirlik.py` tarafından otomatik üretilir. Elle düzenlemeyin.

## 1. Kaynaklar
| Dosya | İçerik | Kayıt |
|---|---|---|
| `T1.csv` | SCADA, 10 dakikalık, 2018 | {tr(len(scada))} |
| `{ptf_yol.name}` | EPİAŞ PTF, saatlik, 2018 (sütunlar: {", ".join(kalite["ptf_sutunlar"])}) | {tr(len(ptf))} |

Birleştirme anahtarı: SCADA zaman damgasının saat başına yuvarlanmış hali (`saat_anahtari`).
PTF ile eşleşmeyen SCADA kaydı: **{tr(ptf_eslesmeyen)}**.

## 2. Eksik zaman aralıkları
- Beklenen 10 dakikalık kayıt (365 gün × 144): **{tr(len(tam_izgara))}**
- Mevcut kayıt: **{tr(len(scada))}** → eksik **{tr(len(eksik))}** kayıt (**{tr(len(eksik) / 6, 1)} saat**, {yuzde(len(eksik) / len(tam_izgara))})
- Eksik blok sayısı: {tr(len(eksik_bloklar))}; 1 saat ve üzeri: {tr(len(uzun_bloklar))}
- Tekrarlanan zaman damgası: {tr(tekrar)}

En uzun eksik bloklar:

| Başlangıç | Bitiş | Kayıt | Saat |
|---|---|---|---|
{chr(10).join(satirlar)}

**Varsayım:** Eksik aralıklar analize katılmadı (rüzgar hızı bilinmediği için teorik üretim
hesaplanamaz). Bu aralıklar SCADA iletişim kesintisi de, türbin duruşu da olabilir; bu nedenle
kayıp rakamları **alt sınır** olarak yorumlanmalıdır (bkz. Açık Sorular).

## 3. Negatif üretim
- Negatif `LV ActivePower` kaydı: **{tr(len(negatif))}**, en düşük değer {tr(kalite['negatif_min_kw'], 2)} kW.
- Yorum: türbin dururken şebekeden çektiği iç tüketim. Üretim hesabında **0'a çekildi**
  (`uretim_kw`), ham değer `uretim_kw_ham` sütununda korundu.

## 4. Aykırı değerler (silinmedi, raporlandı)
- Fiziksel olarak imkânsız rüzgar hızı/yönü (hız <0 veya >40 m/s, yön 0–360 dışı): **{tr(fiziksel_disi)}**
- Nominal gücü ({tr(nominal_kw)} kW) aşan kayıt: **{tr(nominal_asan)}** (en yüksek {tr(maks_uretim, 1)} kW; nominalin
  {yuzde(maks_uretim / nominal_kw - 1, 2)} üstü → kısa süreli aşım, hata sayılmadı)
- Çalışan kayıtlarda, 0,5 m/s rüzgar aralıkları içinde robust z-skoru (medyan ± 3,5·MAD):
  alt aykırı **{tr(aykiri_alt)}**, üst aykırı **{tr(aykiri_ust)}**. Alt aykırılar kaybın kendisidir; silinmedi.
- 13 m/s ve üzeri rüzgarda üretim > 0 fakat nominalin %90'ının altında (olası kısıt/derating): **{tr(tavan_suphesi)}** kayıt.

## 5. Veriden çıkarılan parametreler

### 5.1 Nominal güç
Verideki en yüksek üretim **{tr(maks_uretim, 1)} kW**. 100 kW'a yuvarlanarak nominal güç **{tr(nominal_kw)} kW
({tr(nominal_kw / 1000, 1)} MW)** kabul edildi. Teorik güç eğrisinin tavanı da {tr(teorik_maks)} kW olduğundan tutarlıdır.

### 5.2 Cut-in hızı
- Üretici eğrisine göre (teorik güç > 0 olan en düşük hız): **{tr(cutin_teorik, 1)} m/s**
- Gözlenen: 0,1 m/s aralıklarında medyan üretimin ≈0 eşiğini aştığı ve 6 m/s'ye kadar aşmaya devam ettiği ilk hız: **{tr(cutin_gozlenen, 1)} m/s**

| Rüzgar aralığı (m/s, alt sınır) | Medyan üretim (kW) | Üretimi ≈0 olan kayıt payı |
|---|---|---|
{chr(10).join(med_satir)}

### 5.3 "Yaklaşık sıfır" üretim eşiği
Rüzgar ≥ {tr(cutin_teorik, 1)} m/s olan kayıtlarda üretimi ≤ 0 kW olan **{tr(sifir_ve_alti)}** kayıt var. Hemen üstündeki
aralıkta kayıt sayısı çok düşüktür, yani dağılımda doğal bir boşluk vardır:

| Üretim aralığı | Kayıt |
|---|---|
{chr(10).join(hist_satir)}

(0, 1] kW aralığı, ≤0 kümesinin %1'inden az kayıt içerdiği için eşik **{tr(sifir_esik_kw)} kW** seçildi.

### 5.4 Duruş tanımı
**Duruş = rüzgar hızı ≥ {tr(cutin_gozlenen, 1)} m/s VE üretim ≤ {tr(sifir_esik_kw)} kW** (10 dakikalık kayıt bazında).

Gerekçe: Üretici eğrisi {tr(cutin_teorik, 1)} m/s'de başlasa da türbin {tr(cutin_teorik, 1)}–{tr(cutin_gozlenen, 1)} m/s arasında
kayıtların çoğunda henüz devreye girmemiştir; bu normal devreye giriş davranışını duruş saymak duruş
saatini şişirir. Bu bölgedeki küçük açık "Düşük performans" kaybına yazıldı.

Cut-in seçiminin duruşa etkisi:

| Cut-in | Duruş saati | Duruş kaybı (MWh) |
|---|---|---|
{chr(10).join(cutin_satir)}

## 6. PTF verisi
- {tr(len(ptf))} saat, ortalama **{tr(kalite['ptf_ort'], 2)} TL/MWh**, en düşük {tr(kalite['ptf_min'], 2)}, en yüksek {tr(kalite['ptf_maks'], 2)} TL/MWh
- PTF'nin 0 TL/MWh olduğu saat: {tr(kalite['ptf_sifir_saat'])}
- **Varsayım:** SCADA ve PTF zaman damgalarının ikisi de Türkiye yerel saatidir (UTC+3, 2016'dan beri yaz saati uygulaması yok).

## 7. Diğer varsayımlar
- **Varsayım:** `Theoretical_Power_Curve (KWh)` sütunu, adı KWh olsa da `LV ActivePower (kW)` ile aynı birimde
  (o 10 dakikanın ortalama gücü, kW) kabul edildi; enerjiye çevirirken ikisi de 6'ya ve 1000'e bölündü.
- **Varsayım:** Teorik güç eğrisi o rüzgar hızında ulaşılabilir üretimi gösterir; hava yoğunluğu, türbülans ve
  anemometre hatası düzeltmesi yapılmadı.
"""
(ISLENMIS / "veri_kalite_notlari.md").write_text(notlar, encoding="utf-8")

print("Eşikler:", esikler)
print(f"Eksik kayıt {len(eksik)}, negatif {len(negatif)}, PTF eşleşmeyen {ptf_eslesmeyen}")
print(df.durum.value_counts().to_string())
print(f"Kaydedildi: {ISLENMIS / 'scada_ptf.csv'} ({len(df)} satır)")
