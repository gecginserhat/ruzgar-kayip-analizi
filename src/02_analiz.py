"""
Adım 2 — Analiz
KPI'lar, aylık tablo, kayıp ayrıştırma, Pareto, bakım alarm senaryoları,
önlenebilir kayıp ve duyarlılık analizi. Grafikler outputs/charts/ altına.
Tüm rakamlar outputs/sonuclar.json'a yazılır; diğer bütün dosyalar oradan okur.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ortak import (ISLENMIS, CIKTI, GRAFIK, SONUC_JSON, ESIK_JSON, RENK, AY_ADLARI,
                   tr, yuzde, json_yaz, json_oku, grafik_stili)  # noqa: E402

GRAFIK.mkdir(parents=True, exist_ok=True)
plt = grafik_stili()
from matplotlib.ticker import FuncFormatter  # noqa: E402

esik = json_oku(ESIK_JSON)
kalite = json_oku(ISLENMIS / "veri_kalite.json")
NOMINAL_KW = esik["nominal_kw"]
NOMINAL_MW = NOMINAL_KW / 1000

d = pd.read_csv(ISLENMIS / "scada_ptf.csv", parse_dates=["zaman", "saat_anahtari"])

# ----------------------------------------------------------------------------
# PARAMETRELER (Varsayım — iş birimiyle doğrulanmalı)
# ----------------------------------------------------------------------------
ALARM_SURE_KAYIT = 6                 # 1 saat = 6 × 10 dk
ALARM_MIN_TEORIK_KW = 0.05 * NOMINAL_KW  # düşük rüzgarda oran gürültülü → teorik ≥ nominalin %5'i
SENARYOLAR = [
    {"kod": "S1", "esik": 0.10, "ad": "Duruş odaklı (%10)"},
    {"kod": "S2", "esik": 0.50, "ad": "Dengeli (%50)"},
    {"kod": "S3", "esik": 0.80, "ad": "Hassas (%80)"},
]
BAZ_MUDAHALE_SAAT = 4                # TO-BE: alarmdan sonra sahaya/uzaktan müdahale süresi
BAZ_BASARI = 0.75                    # müdahaleyle giderilebilen kayıp payı
MUDAHALE_SECENEK = [1, 2, 4, 8, 24]
BASARI_SECENEK = [0.50, 0.75, 1.00]
FIYAT_SECENEK = [-0.20, 0.0, 0.20]

# ----------------------------------------------------------------------------
# 1. Yıllık KPI'lar
# ----------------------------------------------------------------------------
kayit = len(d)
saat_veri = kayit / 6
uretim = d.uretim_mwh.sum()
teorik = d.teorik_mwh.sum()
kayip = d.kayip_mwh.sum()
fazla = d.fazla_uretim_mwh.sum()
kayip_tl = d.kayip_tl.sum()
durus_m = d.kayip_turu == "Duruş"
dusuk_m = d.kayip_turu == "Düşük performans"
durus_mwh = d.loc[durus_m, "kayip_mwh"].sum()
dusuk_mwh = d.loc[dusuk_m, "kayip_mwh"].sum()
durus_tl = d.loc[durus_m, "kayip_tl"].sum()
dusuk_tl = d.loc[dusuk_m, "kayip_tl"].sum()
durus_saat = (d.durum == "Duruş").sum() / 6
ruzgarli_saat = (d.ruzgar_hizi_ms >= esik["cutin_gozlenen_ms"]).sum() / 6
uretim_tl = d.uretim_tl.sum()
teorik_tl = d.teorik_tl.sum()

kpi = {
    "kayit": kayit,
    "saat_veri": saat_veri,
    "uretim_mwh": uretim,
    "teorik_mwh": teorik,
    "net_acik_mwh": teorik - uretim,
    "net_acik_oran": (teorik - uretim) / teorik,
    "performans_orani": uretim / teorik,
    "kapasite_faktoru": uretim / (NOMINAL_MW * saat_veri),
    "kapasite_faktoru_8760": uretim / (NOMINAL_MW * 8760),
    "kayip_mwh": kayip,
    "fazla_uretim_mwh": fazla,
    "kayip_tl": kayip_tl,
    "durus_kaybi_mwh": durus_mwh,
    "durus_kaybi_tl": durus_tl,
    "dusuk_perf_kaybi_mwh": dusuk_mwh,
    "dusuk_perf_kaybi_tl": dusuk_tl,
    "durus_pay": durus_mwh / kayip,
    "dusuk_perf_pay": dusuk_mwh / kayip,
    "durus_saat": durus_saat,
    "ruzgarli_saat": ruzgarli_saat,
    "kullanilabilirlik": 1 - durus_saat / ruzgarli_saat,
    "uretim_tl": uretim_tl,
    "teorik_tl": teorik_tl,
    "kayip_tl_ort_fiyat": kayip * d.ptf_tl_mwh.mean(),
    "kayip_birim_deger": kayip_tl / kayip,
    "ptf_ort": kalite["ptf_ort"],
}

# ----------------------------------------------------------------------------
# 2. Aylık tablo
# ----------------------------------------------------------------------------
ay = d.groupby("ay_no").agg(
    uretim_mwh=("uretim_mwh", "sum"), teorik_mwh=("teorik_mwh", "sum"),
    kayip_mwh=("kayip_mwh", "sum"), kayip_tl=("kayip_tl", "sum"),
    kayit=("zaman", "size"))
ay["durus_kaybi_mwh"] = d[durus_m].groupby("ay_no").kayip_mwh.sum()
ay["dusuk_perf_kaybi_mwh"] = d[dusuk_m].groupby("ay_no").kayip_mwh.sum()
ay["durus_kaybi_tl"] = d[durus_m].groupby("ay_no").kayip_tl.sum()
ay["dusuk_perf_kaybi_tl"] = d[dusuk_m].groupby("ay_no").kayip_tl.sum()
ay["durus_saat"] = d[d.durum == "Duruş"].groupby("ay_no").size() / 6
ay = ay.fillna(0)
ay["performans_orani"] = ay.uretim_mwh / ay.teorik_mwh
ay["kapasite_faktoru"] = ay.uretim_mwh / (NOMINAL_MW * ay.kayit / 6)
ay["ay"] = [AY_ADLARI[i - 1] for i in ay.index]
ay = ay.reset_index()
ay.to_csv(CIKTI / "aylik_ozet.csv", index=False, encoding="utf-8-sig", float_format="%.4f")


# ----------------------------------------------------------------------------
# 3. Pareto
# ----------------------------------------------------------------------------
def pareto(tablo, etiket):
    t = tablo.sort_values("kayip_mwh", ascending=False).copy()
    t["pay"] = t.kayip_mwh / t.kayip_mwh.sum()
    t["kumulatif_pay"] = t.pay.cumsum()
    t["etiket"] = t[etiket]
    return t.reset_index(drop=True)


pareto_ay = pareto(ay[["ay", "kayip_mwh", "kayip_tl", "durus_kaybi_mwh", "dusuk_perf_kaybi_mwh"]], "ay")
rz = d.groupby(["ruzgar_araligi_sira", "ruzgar_araligi"]).agg(
    kayip_mwh=("kayip_mwh", "sum"), kayip_tl=("kayip_tl", "sum"),
    saat=("zaman", lambda s: len(s) / 6)).reset_index()
rz["durus_kaybi_mwh"] = rz.ruzgar_araligi_sira.map(d[durus_m].groupby("ruzgar_araligi_sira").kayip_mwh.sum()).fillna(0)
rz["dusuk_perf_kaybi_mwh"] = rz.ruzgar_araligi_sira.map(d[dusuk_m].groupby("ruzgar_araligi_sira").kayip_mwh.sum()).fillna(0)
rz = rz[rz.kayip_mwh > 0]
pareto_rz = pareto(rz, "ruzgar_araligi")
pareto_ay.to_csv(CIKTI / "pareto_ay.csv", index=False, encoding="utf-8-sig", float_format="%.4f")
pareto_rz.to_csv(CIKTI / "pareto_ruzgar.csv", index=False, encoding="utf-8-sig", float_format="%.4f")


def ilk_n_pay(t, n):
    return float(t.kumulatif_pay.iloc[n - 1])


def yuzde80_icin_n(t):
    return int((t.kumulatif_pay < 0.8).sum() + 1)


# ----------------------------------------------------------------------------
# 3b. Duruş olayları (ardışık duruş kayıtları) ve güç sınırlaması (tavan)
# ----------------------------------------------------------------------------
dm = d.durum == "Duruş"
olay_id = ((dm != dm.shift()) | (d.zaman.diff() != pd.Timedelta("10min"))).cumsum()
durus_olay = d[dm].assign(olay=olay_id[dm]).groupby("olay").agg(
    baslangic=("zaman", "min"), bitis=("zaman", "max"), kayit=("zaman", "size"),
    kayip_mwh=("kayip_mwh", "sum"), kayip_tl=("kayip_tl", "sum"),
    ort_ruzgar=("ruzgar_hizi_ms", "mean")).sort_values("kayip_mwh", ascending=False).reset_index(drop=True)
durus_olay["bitis"] = durus_olay.bitis + pd.Timedelta("10min")
durus_olay["sure_saat"] = durus_olay.kayit / 6
durus_olay.to_csv(CIKTI / "durus_olaylari.csv", index=False, encoding="utf-8-sig",
                  float_format="%.4f", date_format="%Y-%m-%d %H:%M")
top5 = durus_olay.head(5)
durus_ozet = {
    "olay_sayisi": len(durus_olay),
    "olay_1saat_ustu": int((durus_olay.sure_saat >= 1).sum()),
    "en_buyuk5_mwh": float(top5.kayip_mwh.sum()),
    "en_buyuk5_tl": float(top5.kayip_tl.sum()),
    "en_buyuk5_pay": float(top5.kayip_mwh.sum() / durus_mwh),
    "en_buyuk5_saat": float(top5.sure_saat.sum()),
    "en_buyuk5": [{"baslangic": r.baslangic.strftime("%d.%m.%Y %H:%M"), "bitis": r.bitis.strftime("%d.%m.%Y %H:%M"),
                   "sure_saat": r.sure_saat, "kayip_mwh": r.kayip_mwh, "kayip_tl": r.kayip_tl,
                   "ort_ruzgar": r.ort_ruzgar} for r in top5.itertuples()],
}

# Güç sınırlaması: teorik nominaldeyken (≥13 m/s) üretimin yoğunlaştığı, nominalin altındaki 25 kW'lık mod aralığı
yuksek = d[(d.teorik_kw >= NOMINAL_KW) & (d.uretim_kw > 0.9 * NOMINAL_KW) & (d.uretim_kw < 0.98 * NOMINAL_KW)]
kova = (yuksek.uretim_kw // 25) * 25
mod_alt = float(kova.value_counts().idxmax())
tavan = yuksek[(yuksek.uretim_kw >= mod_alt) & (yuksek.uretim_kw < mod_alt + 25)]
tavan_ozet = {
    "aralik_alt_kw": mod_alt, "aralik_ust_kw": mod_alt + 25,
    "medyan_kw": float(tavan.uretim_kw.median()),
    "saat": len(tavan) / 6, "kayip_mwh": float(tavan.kayip_mwh.sum()),
    "kayip_tl": float(tavan.kayip_tl.sum()),
    "aylar": [AY_ADLARI[m - 1] for m, n in tavan.ay_no.value_counts().sort_index().items() if n >= 6 * 10],
}

# ----------------------------------------------------------------------------
# 4. Bakım alarm senaryoları
#    Kural: art arda ALARM_SURE_KAYIT kayıt (1 saat) boyunca
#           teorik ≥ ALARM_MIN_TEORIK_KW VE üretim < %X × teorik  → alarm
#    Bir koşul dizisi (olay) en fazla bir alarm üretir. Veri boşluğu diziyi böler.
# ----------------------------------------------------------------------------
yeni_blok = d.zaman.diff() != pd.Timedelta("10min")


def senaryo_calistir(x):
    kosul = (d.teorik_kw >= ALARM_MIN_TEORIK_KW) & (d.uretim_kw < x * d.teorik_kw)
    dizi_id = ((kosul != kosul.shift()) | yeni_blok).cumsum()
    k = d[kosul].assign(dizi=dizi_id[kosul])
    k["sira"] = k.groupby("dizi").cumcount()          # dizideki 0 tabanlı sıra
    uzunluk = k.groupby("dizi").size()
    alarmli = uzunluk[uzunluk >= ALARM_SURE_KAYIT].index
    k = k[k.dizi.isin(alarmli)].copy()
    olay = k.groupby("dizi").agg(
        baslangic=("zaman", "min"), bitis=("zaman", "max"), kayit=("zaman", "size"),
        kayip_mwh=("kayip_mwh", "sum"), kayip_tl=("kayip_tl", "sum"))
    olay["alarm_zamani"] = olay.baslangic + pd.Timedelta(minutes=10 * ALARM_SURE_KAYIT)
    olay["sure_saat"] = olay.kayit / 6
    alarm_sonrasi = k[k.sira >= ALARM_SURE_KAYIT]
    olay["alarm_sonrasi_kayip_mwh"] = alarm_sonrasi.groupby("dizi").kayip_mwh.sum()
    olay["alarm_sonrasi_kayip_tl"] = alarm_sonrasi.groupby("dizi").kayip_tl.sum()
    baz_sinir = ALARM_SURE_KAYIT + int(BAZ_MUDAHALE_SAAT * 6)
    baz = k[k.sira >= baz_sinir]
    olay["onlenebilir_mwh_baz"] = baz.groupby("dizi").kayip_mwh.sum() * BAZ_BASARI
    olay["onlenebilir_tl_baz"] = baz.groupby("dizi").kayip_tl.sum() * BAZ_BASARI
    olay = olay.fillna(0)
    # Alarmdan sonraki 1 saat içinde kendiliğinden biten olay → gereksiz alarm adayı
    olay["kendiliginden_duzelen"] = olay.kayit < 2 * ALARM_SURE_KAYIT

    def onlenebilir(r_saat, basari, fiyat_degisim=0.0):
        sinir = ALARM_SURE_KAYIT + int(r_saat * 6)
        s = k[k.sira >= sinir]
        return (s.kayip_mwh.sum() * basari,
                s.kayip_tl.sum() * basari * (1 + fiyat_degisim))

    return olay.reset_index(drop=True), onlenebilir


senaryo_sonuc = []
onlenebilir_fn = {}
olaylar = {}
for s in SENARYOLAR:
    olay, fn = senaryo_calistir(s["esik"])
    olaylar[s["kod"]] = olay
    onlenebilir_fn[s["kod"]] = fn
    onl_mwh, onl_tl = fn(BAZ_MUDAHALE_SAAT, BAZ_BASARI)
    alarm = len(olay)
    senaryo_sonuc.append({
        **s,
        "alarm": alarm,
        "alarm_ayda": alarm / 12,
        "kendiliginden_duzelen": int(olay.kendiliginden_duzelen.sum()),
        "kendiliginden_duzelen_oran": float(olay.kendiliginden_duzelen.mean()) if alarm else 0.0,
        "kapsanan_kayip_mwh": float(olay.kayip_mwh.sum()),
        "kapsanan_kayip_pay": float(olay.kayip_mwh.sum() / kayip),
        "erken_yakalanan_mwh": float(olay.alarm_sonrasi_kayip_mwh.sum()),
        "erken_yakalanan_tl": float(olay.alarm_sonrasi_kayip_tl.sum()),
        "erken_yakalanan_pay": float(olay.alarm_sonrasi_kayip_mwh.sum() / kayip),
        "onlenebilir_mwh": onl_mwh,
        "onlenebilir_tl": onl_tl,
        "onlenebilir_pay": onl_mwh / kayip,
        "alarm_basi_onlenebilir_tl": onl_tl / alarm if alarm else 0.0,
        "medyan_olay_saat": float(olay.sure_saat.median()) if alarm else 0.0,
    })

# Önerilen senaryo: gereksiz alarm oranı ≤ %50 olanlar içinde en çok önlenebilir TL
uygun = [s for s in senaryo_sonuc if s["kendiliginden_duzelen_oran"] <= 0.5]
onerilen = max(uygun, key=lambda s: s["onlenebilir_tl"])
ON = onerilen["kod"]
olaylar[ON].assign(senaryo=ON).to_csv(CIKTI / "alarm_olaylari.csv", index=False,
                                       encoding="utf-8-sig", float_format="%.4f",
                                       date_format="%Y-%m-%d %H:%M:%S")
pd.concat([o.assign(senaryo=k) for k, o in olaylar.items()]).to_csv(
    CIKTI / "alarm_olaylari_tum_senaryolar.csv", index=False, encoding="utf-8-sig",
    float_format="%.4f", date_format="%Y-%m-%d %H:%M:%S")
pd.DataFrame(senaryo_sonuc).to_csv(CIKTI / "senaryolar.csv", index=False,
                                   encoding="utf-8-sig", float_format="%.4f")

# ----------------------------------------------------------------------------
# 5. Duyarlılık analizi (önerilen senaryo)
# ----------------------------------------------------------------------------
fn = onlenebilir_fn[ON]
izgara = []
for r in MUDAHALE_SECENEK:
    for b in BASARI_SECENEK:
        m, t = fn(r, b)
        izgara.append({"mudahale_saat": r, "basari": b, "onlenebilir_mwh": m, "onlenebilir_tl": t})
tornado = []
baz_tl = fn(BAZ_MUDAHALE_SAAT, BAZ_BASARI)[1]
for ad, dusuk_arg, yuksek_arg in [
    ("Müdahale süresi (24 sa ↔ 1 sa)", dict(r_saat=24, basari=BAZ_BASARI), dict(r_saat=1, basari=BAZ_BASARI)),
    ("Giderme başarısı (%50 ↔ %100)", dict(r_saat=BAZ_MUDAHALE_SAAT, basari=0.5), dict(r_saat=BAZ_MUDAHALE_SAAT, basari=1.0)),
    ("Elektrik fiyatı (−%20 ↔ +%20)", dict(r_saat=BAZ_MUDAHALE_SAAT, basari=BAZ_BASARI, fiyat_degisim=-0.2),
     dict(r_saat=BAZ_MUDAHALE_SAAT, basari=BAZ_BASARI, fiyat_degisim=0.2)),
]:
    tornado.append({"degisken": ad, "dusuk_tl": fn(**dusuk_arg)[1], "yuksek_tl": fn(**yuksek_arg)[1]})
pd.DataFrame(izgara).to_csv(CIKTI / "duyarlilik.csv", index=False, encoding="utf-8-sig", float_format="%.4f")
iz_tl = [x["onlenebilir_tl"] for x in izgara]

# ----------------------------------------------------------------------------
# 6. Grafikler
# ----------------------------------------------------------------------------
mwh_fmt = FuncFormatter(lambda v, _: tr(v))


def kaydet(fig, ad):
    fig.savefig(GRAFIK / ad)
    plt.close(fig)


# 6.1 Aylık gerçekleşen vs teorik
fig, ax = plt.subplots(figsize=(10, 4.6))
x = np.arange(12)
w = 0.38
ax.bar(x - w / 2 - 0.01, ay.teorik_mwh, w, color=RENK["notr_acik"], label="Teorik üretim")
ax.bar(x + w / 2 + 0.01, ay.uretim_mwh, w, color=RENK["seri1"], label="Gerçekleşen üretim")
for i, r in ay.iterrows():
    ax.text(i + w / 2, r.uretim_mwh + 15, yuzde(r.performans_orani, 0), ha="center", va="bottom",
            fontsize=8, color=RENK["metin2"])
ax.set_xticks(x, [a[:3] for a in ay.ay])
ax.yaxis.set_major_formatter(mwh_fmt)
ax.set_ylabel("MWh")
ax.set_title("Aylık teorik ve gerçekleşen üretim (çubuk üstü: performans oranı)")
ax.legend(loc="upper left", ncol=2)
kaydet(fig, "01_aylik_uretim.png")

# 6.2 Kayıp şelalesi
fig, ax = plt.subplots(figsize=(9, 4.6))
adimlar = [("Teorik\nüretim", teorik, 0, RENK["notr"]),
           ("Duruş\nkaybı", -durus_mwh, teorik, RENK["seri1"]),
           ("Düşük perf.\nkaybı", -dusuk_mwh, teorik - durus_mwh, RENK["seri2"]),
           ("Teorik üstü\nüretim", fazla, teorik - kayip, RENK["seri3"]),
           ("Gerçekleşen\nüretim", uretim, 0, RENK["notr"])]
for i, (ad, deger, taban, renk) in enumerate(adimlar):
    alt = taban + min(deger, 0)
    ax.bar(i, abs(deger), bottom=alt, color=renk, width=0.6)
    ax.text(i, alt + abs(deger) + 120, ("−" if deger < 0 else ("+" if i == 3 else "")) + tr(abs(deger)),
            ha="center", fontsize=9, color=RENK["metin"])
ax.set_xticks(range(5), [a[0] for a in adimlar])
ax.yaxis.set_major_formatter(mwh_fmt)
ax.set_ylabel("MWh")
ax.set_ylim(0, teorik * 1.1)
ax.set_title(f"Teorikten gerçekleşene: {tr(kayip)} MWh brüt kayıp")
kaydet(fig, "02_kayip_selalesi.png")


# 6.3 / 6.4 Pareto (kümülatif pay çubuk üstünde metin — ikinci eksen yok)
def pareto_ciz(t, baslik, dosya, etiket_kisalt=lambda s: s):
    fig, ax = plt.subplots(figsize=(10, 4.6))
    x = np.arange(len(t))
    ax.bar(x, t.durus_kaybi_mwh, 0.7, color=RENK["seri1"], label="Duruş kaybı")
    ax.bar(x, t.dusuk_perf_kaybi_mwh, 0.7, bottom=t.durus_kaybi_mwh, color=RENK["seri2"],
           label="Düşük performans kaybı", edgecolor="white", linewidth=1)
    for i, r in t.iterrows():
        ax.text(i, r.kayip_mwh + t.kayip_mwh.max() * 0.015, yuzde(r.kumulatif_pay, 0),
                ha="center", fontsize=8, color=RENK["metin2"])
    ax.set_xticks(x, [etiket_kisalt(e) for e in t.etiket], rotation=0 if len(t) <= 12 else 30)
    ax.yaxis.set_major_formatter(mwh_fmt)
    ax.set_ylabel("Kayıp (MWh)")
    ax.set_title(baslik)
    ax.legend(loc="upper right")
    ax.set_ylim(0, t.kayip_mwh.max() * 1.12)
    kaydet(fig, dosya)


pareto_ciz(pareto_ay, "Kaybın aylara göre Pareto'su (çubuk üstü: kümülatif pay)", "03_pareto_ay.png",
           lambda s: s[:3])
pareto_ciz(pareto_rz, "Kaybın rüzgar hızı aralıklarına göre Pareto'su (çubuk üstü: kümülatif pay)",
           "04_pareto_ruzgar.png", lambda s: s.replace(" m/s", ""))

# 6.5 Güç eğrisi
fig, ax = plt.subplots(figsize=(9, 5))
calis = d[d.durum.isin(["Çalışıyor", "Devreye giriş bölgesi", "Rüzgar yetersiz"])]
ax.scatter(calis.ruzgar_hizi_ms, calis.uretim_kw, s=2, color=RENK["seri1"], alpha=0.15, linewidths=0,
           label="Çalışıyor", rasterized=True)
dr = d[d.durum == "Duruş"]
ax.scatter(dr.ruzgar_hizi_ms, dr.uretim_kw, s=8, color=RENK["seri2"], alpha=0.6, linewidths=0,
           label=f"Duruş ({tr(durus_saat)} saat)")
egri = d.groupby((d.ruzgar_hizi_ms * 4).round() / 4).teorik_kw.median()
ax.plot(egri.index, egri.values, color=RENK["metin"], lw=2, label="Teorik güç eğrisi")
ax.axvline(esik["cutin_gozlenen_ms"], color=RENK["notr"], lw=1, ls="--")
ax.text(esik["cutin_gozlenen_ms"] + 0.2, NOMINAL_KW * 0.55,
        f"gözlenen cut-in\n{tr(esik['cutin_gozlenen_ms'], 1)} m/s", fontsize=8, color=RENK["metin2"])
ax.yaxis.set_major_formatter(mwh_fmt)
ax.set_xlabel("Rüzgar hızı (m/s)")
ax.set_ylabel("Güç (kW)")
ax.grid(axis="x", color=RENK["izgara"])
ax.set_title("Gerçekleşen güç ve teorik güç eğrisi (10 dk kayıtlar)")
leg = ax.legend(loc="lower right", markerscale=3)
for h in leg.legend_handles:
    h.set_alpha(1)
kaydet(fig, "05_guc_egrisi.png")

# 6.6 Senaryo karşılaştırması (iki panel: farklı ölçekler)
fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4.2))
kodlar = [f"{s['kod']}\n{s['ad']}" for s in senaryo_sonuc]
xx = np.arange(len(senaryo_sonuc))
a1.bar(xx, [s["alarm"] - s["kendiliginden_duzelen"] for s in senaryo_sonuc], 0.6, color=RENK["seri1"],
       label="Süren olay")
a1.bar(xx, [s["kendiliginden_duzelen"] for s in senaryo_sonuc], 0.6,
       bottom=[s["alarm"] - s["kendiliginden_duzelen"] for s in senaryo_sonuc],
       color=RENK["notr_acik"], label="1 saatte kendiliğinden düzelen", edgecolor="white")
for i, s in enumerate(senaryo_sonuc):
    a1.text(i, s["alarm"] + 4, tr(s["alarm"]), ha="center", fontsize=9)
a1.set_xticks(xx, kodlar, fontsize=8)
a1.set_title("Yıllık alarm sayısı")
a1.legend(loc="upper left", fontsize=8)
a1.set_ylim(0, max(s["alarm"] for s in senaryo_sonuc) * 1.2)
a2.bar(xx, [s["onlenebilir_tl"] / 1000 for s in senaryo_sonuc], 0.6, color=RENK["seri1"])
for i, s in enumerate(senaryo_sonuc):
    a2.text(i, s["onlenebilir_tl"] / 1000 + 1.5, tr(s["onlenebilir_tl"] / 1000, 1), ha="center", fontsize=9)
a2.set_xticks(xx, kodlar, fontsize=8)
a2.set_title("Önlenebilir kayıp (bin TL, baz varsayım)")
a2.set_ylim(0, max(s["onlenebilir_tl"] for s in senaryo_sonuc) / 1000 * 1.2)
fig.tight_layout()
kaydet(fig, "06_senaryolar.png")

# 6.7 Duyarlılık ısı haritası (tek renk, sıralı)
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
cmap = LinearSegmentedColormap.from_list("mavi", ["#cce3fd", "#6aabf1", "#257de0", "#0e3d7e"])
m = np.array([[x["onlenebilir_tl"] / 1000 for x in izgara if x["mudahale_saat"] == r] for r in MUDAHALE_SECENEK])
fig, ax = plt.subplots(figsize=(7, 4.2))
ax.imshow(m, cmap=cmap, aspect="auto")
for i in range(m.shape[0]):
    for j in range(m.shape[1]):
        renk = "white" if m[i, j] > m.max() * 0.55 else RENK["metin"]
        ax.text(j, i, tr(m[i, j], 1), ha="center", va="center", fontsize=10, color=renk,
                fontweight="bold" if (MUDAHALE_SECENEK[i] == BAZ_MUDAHALE_SAAT and BASARI_SECENEK[j] == BAZ_BASARI) else None)
ax.set_xticks(range(len(BASARI_SECENEK)), [yuzde(b, 0) for b in BASARI_SECENEK])
ax.set_yticks(range(len(MUDAHALE_SECENEK)), [f"{r} saat" for r in MUDAHALE_SECENEK])
ax.set_xlabel("Müdahaleyle giderilebilen kayıp payı")
ax.set_ylabel("Alarmdan müdahaleye süre")
ax.grid(False)
ax.set_title(f"Önlenebilir kayıp, bin TL ({ON}; kalın: baz)")
kaydet(fig, "07_duyarlilik.png")

# ----------------------------------------------------------------------------
# 7. Sonuçları yaz
# ----------------------------------------------------------------------------
sonuc = {
    "esikler": esik,
    "kalite": kalite,
    "parametreler": {
        "alarm_sure_saat": ALARM_SURE_KAYIT / 6,
        "alarm_min_teorik_kw": ALARM_MIN_TEORIK_KW,
        "alarm_min_teorik_pay": ALARM_MIN_TEORIK_KW / NOMINAL_KW,
        "baz_mudahale_saat": BAZ_MUDAHALE_SAAT,
        "baz_basari": BAZ_BASARI,
        "mudahale_secenek": MUDAHALE_SECENEK,
        "basari_secenek": BASARI_SECENEK,
    },
    "kpi": kpi,
    "aylik": ay.to_dict(orient="records"),
    "pareto_ay": pareto_ay[["etiket", "kayip_mwh", "kayip_tl", "pay", "kumulatif_pay"]].to_dict(orient="records"),
    "pareto_ruzgar": pareto_rz[["etiket", "kayip_mwh", "kayip_tl", "saat", "pay", "kumulatif_pay", "durus_kaybi_mwh", "dusuk_perf_kaybi_mwh"]].to_dict(orient="records"),
    "pareto_ozet": {
        "ay_ilk3_pay": ilk_n_pay(pareto_ay, 3),
        "ay_ilk3": list(pareto_ay.etiket[:3]),
        "ay_80_icin_n": yuzde80_icin_n(pareto_ay),
        "ruzgar_ilk3_pay": ilk_n_pay(pareto_rz, 3),
        "ruzgar_ilk3": list(pareto_rz.etiket[:3]),
        "ruzgar_80_icin_n": yuzde80_icin_n(pareto_rz),
    },
    "durus_olaylari": durus_ozet,
    "tavan": tavan_ozet,
    "senaryolar": senaryo_sonuc,
    "onerilen_senaryo": ON,
    "onerilen": onerilen,
    "duyarlilik": izgara,
    "duyarlilik_min_tl": min(iz_tl),
    "duyarlilik_maks_tl": max(iz_tl),
    "tornado": tornado,
    "baz_onlenebilir_tl": baz_tl,
}
json_yaz(SONUC_JSON, sonuc)

print(f"Teorik {tr(teorik, 1)} MWh | Gerçek {tr(uretim, 1)} MWh | PR {yuzde(kpi['performans_orani'])} | "
      f"KF {yuzde(kpi['kapasite_faktoru'])}")
print(f"Kayıp {tr(kayip, 1)} MWh = {tr(kayip_tl)} TL | Duruş {tr(durus_mwh, 1)} MWh ({tr(durus_tl)} TL), "
      f"Düşük perf {tr(dusuk_mwh, 1)} MWh ({tr(dusuk_tl)} TL) | Duruş saati {tr(durus_saat, 1)}")
for s in senaryo_sonuc:
    print(f"{s['kod']} {s['ad']}: alarm {s['alarm']} (kendiliğinden {s['kendiliginden_duzelen']}), "
          f"erken yakalanan {tr(s['erken_yakalanan_mwh'], 1)} MWh, önlenebilir {tr(s['onlenebilir_mwh'], 1)} MWh "
          f"= {tr(s['onlenebilir_tl'])} TL")
print("Önerilen:", ON, "| Pareto ay ilk 3:", sonuc["pareto_ozet"]["ay_ilk3"], yuzde(sonuc["pareto_ozet"]["ay_ilk3_pay"]))
print("Duyarlılık aralığı:", tr(min(iz_tl)), "–", tr(max(iz_tl)), "TL")
