"""
Adım 8 — Tutarlılık kontrolü
1) Ana KPI'ları işlenmiş veriden BAĞIMSIZ olarak yeniden hesaplar ve sonuclar.json ile karşılaştırır.
2) Tüm çıktı dosyalarındaki (md, docx, pptx, html, M) her rakamı çıkarır; sonuclar.json'dan
   türetilebilen bir değer ya da belgelenmiş bir yöntem sabiti değilse hata verir.
3) Ana rakamların her teslim dosyasında aynı biçimde geçtiğini doğrular.
Çıkış kodu: 0 = tutarlı, 1 = sorun var.
"""
import re
import sys
from pathlib import Path

import pandas as pd
from docx import Document
from pptx import Presentation

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ortak import KOK, SONUC_JSON, ISLENMIS, CIKTI, tr, yuzde, json_oku  # noqa: E402

S = json_oku(SONUC_JSON)
K, E = S["kpi"], S["esikler"]
sorunlar = []

# -----------------------------------------------------------------------------
# 1. Bağımsız yeniden hesaplama
# -----------------------------------------------------------------------------
d = pd.read_csv(ISLENMIS / "scada_ptf.csv")
ham = pd.read_csv(KOK / "data" / "T1.csv", encoding="utf-8-sig")
uretim = ham["LV ActivePower (kW)"].clip(lower=0).sum() / 6 / 1000
teorik = ham["Theoretical_Power_Curve (KWh)"].sum() / 6 / 1000
kayip = (ham["Theoretical_Power_Curve (KWh)"] - ham["LV ActivePower (kW)"].clip(lower=0)).clip(lower=0).sum() / 6000
yeniden = {
    "uretim_mwh": uretim, "teorik_mwh": teorik, "kayip_mwh": kayip,
    "performans_orani": uretim / teorik,
    "kayip_tl": d.kayip_tl.sum(),
    "durus_saat": (d.durum == "Duruş").sum() / 6,
    "durus_kaybi_mwh": d.loc[d.kayip_turu == "Duruş", "kayip_mwh"].sum(),
}
for k, v in yeniden.items():
    if abs(v - K[k]) > 1e-6 * max(1, abs(v)):
        sorunlar.append(f"[yeniden hesap] {k}: veri {v} ≠ sonuclar.json {K[k]}")
alarm = pd.read_csv(CIKTI / "alarm_olaylari.csv")
if len(alarm) != S["onerilen"]["alarm"]:
    sorunlar.append(f"[alarm] satır {len(alarm)} ≠ {S['onerilen']['alarm']}")
if abs(alarm.onlenebilir_tl_baz.sum() - S["onerilen"]["onlenebilir_tl"]) > 1:
    sorunlar.append("[alarm] önlenebilir TL toplamı json ile tutmuyor")
TOL = 1e-3  # MWh; raporlarda en ince gösterim 0,1 MWh, işlenmiş CSV 6 ondalıklı
if abs(K["durus_kaybi_mwh"] + K["dusuk_perf_kaybi_mwh"] - K["kayip_mwh"]) > TOL:
    sorunlar.append("[iç tutarlılık] duruş + düşük perf ≠ brüt kayıp")
if abs(K["kayip_mwh"] - K["fazla_uretim_mwh"] - K["net_acik_mwh"]) > TOL:
    sorunlar.append("[iç tutarlılık] brüt − fazla ≠ net açık")
if abs(sum(a["kayip_tl"] for a in S["aylik"]) - K["kayip_tl"]) > 1e-3:
    sorunlar.append("[iç tutarlılık] aylık kayıp TL toplamı ≠ yıllık")

# -----------------------------------------------------------------------------
# 2. İzin verilen değerler kümesi
# -----------------------------------------------------------------------------
izinli = set()


def sayilari_topla(o):
    if isinstance(o, dict):
        for v in o.values():
            sayilari_topla(v)
    elif isinstance(o, list):
        for v in o:
            sayilari_topla(v)
    elif isinstance(o, (int, float)) and not isinstance(o, bool):
        for n in range(0, 3):
            izinli.add(tr(o, n))
            izinli.add(tr(abs(o), n))
            if abs(o) <= 2:
                izinli.add(yuzde(o, n).lstrip("%"))
            izinli.add(tr(o / 1000, n))
            izinli.add(tr(o * 100, n))


sayilari_topla(S)
# Türetilmiş değerler (metinde hesaplanan)
for x in [S["onerilen"]["alarm_ayda"], K["durus_kaybi_mwh"] / K["kayip_mwh"],
          S["durus_olaylari"]["en_buyuk5"][0]["kayip_mwh"] / K["durus_kaybi_mwh"],
          E["maks_uretim_kw"] / E["nominal_kw"] - 1]:
    for n in range(3):
        izinli.add(tr(x, n)); izinli.add(yuzde(x, n).lstrip("%"))
for t in S["tornado"]:
    izinli.add(tr(t["yuksek_tl"] - t["dusuk_tl"]))
for a in S["aylik"]:
    izinli.add(yuzde(a["durus_kaybi_mwh"] / a["kayip_mwh"], 0).lstrip("%"))

# Belgelenmiş yöntem/hedef sabitleri (veri değil; dokümanda gerekçeli)
SABITLER = {
    "0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14", "15", "20", "24", "25", "30",
    "40", "50", "60", "70", "75", "80", "90", "100", "1000", "1.000", "144", "365", "2018", "2019", "8.760",
    "52.560", "61400", "2016",  # 2016: kalıcı yaz saati (V6 gerekçesi)
    "99,5", "0,1", "0,5", "3,5", "16", "28", "9.000", "13.000", "1280", "720",
}
izinli |= SABITLER

# -----------------------------------------------------------------------------
# 3. Dosyaları oku
# -----------------------------------------------------------------------------


def md_metni(yol, kod_bloklari=False):
    s = yol.read_text(encoding="utf-8")
    if not kod_bloklari:
        s = re.sub(r"```.*?```", " ", s, flags=re.S)
        s = re.sub(r"`[^`]*`", " ", s)
    return s


def docx_metni(yol):
    doc = Document(yol)
    parca = [p.text for p in doc.paragraphs]
    for t in doc.tables:
        for r in t.rows:
            parca += [c.text for c in r.cells]
    return "\n".join(parca)


def pptx_metni(yol):
    prs = Presentation(yol)
    parca = []
    for sl in prs.slides:
        for sh in sl.shapes:
            if sh.has_text_frame:
                parca.append(sh.text_frame.text)
            if sh.has_table:
                parca += [c.text for r in sh.table.rows for c in r.cells]
            if sh.has_chart:
                for pl in sh.chart.plots:
                    for se in pl.series:
                        for i in range(len(list(se.values))):
                            try:
                                dl = se.points[i].data_label
                                if dl.has_text_frame:
                                    parca.append(dl.text_frame.text)
                            except Exception:
                                pass
        parca.append(sl.notes_slide.notes_text_frame.text)
    return "\n".join(parca)


def html_metni(yol):
    s = yol.read_text(encoding="utf-8")
    gorunen = re.sub(r"<script>.*?</script>", " ", s, flags=re.S)
    gorunen = re.sub(r"<style>.*?</style>", " ", gorunen, flags=re.S)
    gorunen = re.sub(r"<[^>]+>", " ", gorunen)
    # script içindeki biçimlenmiş metinler ("f": {...} değerleri)
    gomulu = " ".join(re.findall(r'"(?:f_tl|f_mwh|kum_mwh|[a-z_]+)": "([^"]+)"', s))
    return gorunen + " " + gomulu


dosyalar = {
    "README.md": md_metni(KOK / "README.md"),
    "docs/is_analizi_dokumani.md": md_metni(KOK / "docs" / "is_analizi_dokumani.md"),
    "docs/is_analizi_dokumani.docx": docx_metni(KOK / "docs" / "is_analizi_dokumani.docx"),
    "docs/sunum.pptx": pptx_metni(KOK / "docs" / "sunum.pptx"),
    "docs/linkedin.md": md_metni(KOK / "docs" / "linkedin.md"),
    "outputs/dashboard.html": html_metni(CIKTI / "dashboard.html"),
    "powerbi/kontrol_listesi.md": md_metni(KOK / "powerbi" / "kontrol_listesi.md"),
    "powerbi/rapor_rehberi.md": md_metni(KOK / "powerbi" / "rapor_rehberi.md"),
    "powerbi/dax_olculer.md": md_metni(KOK / "powerbi" / "dax_olculer.md"),
    "powerbi/veri_modeli.md": md_metni(KOK / "powerbi" / "veri_modeli.md"),
    "data/processed/veri_kalite_notlari.md": md_metni(ISLENMIS / "veri_kalite_notlari.md"),
}

# Rakam olmayan kalıpları temizle: tarih/saat, kimlikler, dosya adları, birimler içindeki sayılar
TEMIZLE = [
    r"\d{2}\.\d{2}\.\d{4}(?: \d{2}:\d{2})?", r"\d{4}-\d{2}-\d{2}(?: \d{2}:\d{2}(?::\d{2})?)?", r"\b\d{1,2}:\d{2}\b",
    r"\b(?:S|FR|NFR|US|H|V|AS|R|S|Ç|T|AY)-?\d+\b", r"\bAy \d+(?:–\d+)?\b", r"\b\w+\.(?:csv|xlsx|py|md|png|json|m|docx|pptx|html|mmd)\b",
    r"\b\d{2}_\w+", r"UTC\+3", r"IEC 61400-12", r"\bm/s\b", r"PTF-\d+-\d+", r"#\d+", r"\bP\d+\b", r"\b\d+\s*(?:pt|px)\b",
    r"\bH[1-4]\b", r"\bR[1-7]\b", r"\bQ\d\b", r"\b[0-9a-f]{6}\b", r"\bsa\b",
]
SAYI = re.compile(r"(?<![\w.,])%?\d{1,3}(?:\.\d{3})+(?:,\d+)?(?![\w])|(?<![\w.,])%?\d+(?:,\d+)?(?![\w])")

for ad, metin in dosyalar.items():
    m = metin
    for desen in TEMIZLE:
        m = re.sub(desen, " ", m)
    for x in SAYI.finditer(m):
        tok = x.group(0).lstrip("%")
        if tok not in izinli:
            bas = max(0, x.start() - 50)
            sorunlar.append(f"[bilinmeyen rakam] {ad}: '{x.group(0)}' … {m[bas:x.end() + 30].strip()!r}")

# -----------------------------------------------------------------------------
# 4. Ana rakamlar her teslim dosyasında aynı biçimde geçiyor mu?
# -----------------------------------------------------------------------------
ana = {
    "net açık oranı": yuzde(K["net_acik_oran"]),
    "kayıp TL": tr(K["kayip_tl"]),
    "önlenebilir TL": tr(S["onerilen"]["onlenebilir_tl"]),
}
for ad in ["README.md", "docs/is_analizi_dokumani.md", "docs/is_analizi_dokumani.docx", "docs/sunum.pptx",
           "docs/linkedin.md"]:
    for k, v in ana.items():
        if v not in dosyalar[ad]:
            sorunlar.append(f"[eksik ana rakam] {ad}: {k} ({v}) bulunamadı")
for k, v in {"kayıp TL": tr(K["kayip_tl"]), "performans oranı": yuzde(K["performans_orani"])}.items():
    for ad in ["outputs/dashboard.html", "powerbi/kontrol_listesi.md"]:
        if v not in dosyalar[ad]:
            sorunlar.append(f"[eksik ana rakam] {ad}: {k} ({v})")

# M kodundaki eşikler
m_kodu = (KOK / "powerbi" / "power_query.m").read_text(encoding="utf-8")
for etiket, deger in [("NominalKW", int(E["nominal_kw"])), ("CutInMs", E["cutin_gozlenen_ms"]),
                      ("SifirEsikKW", E["sifir_uretim_esigi_kw"])]:
    if not re.search(rf"{etiket}\s*=\s*{re.escape(str(deger))}\b", m_kodu):
        sorunlar.append(f"[M kodu] {etiket} = {deger} bulunamadı")
dax = (KOK / "powerbi" / "dax_olculer.md").read_text(encoding="utf-8")
if f">= {E['cutin_gozlenen_ms']}" not in dax or f"Nominal MW = {E['nominal_kw'] / 1000}" not in dax:
    sorunlar.append("[DAX] eşikler json ile tutmuyor")

# -----------------------------------------------------------------------------
print(f"Kontrol edilen dosya: {len(dosyalar) + 1}, izinli değer: {len(izinli)}")
if sorunlar:
    print(f"\n{len(sorunlar)} SORUN:")
    for s in sorunlar:
        print(" -", s)
    sys.exit(1)
print("✓ Tüm rakamlar tutarlı: bağımsız yeniden hesap, dosyalar arası rakamlar, M/DAX eşikleri.")
