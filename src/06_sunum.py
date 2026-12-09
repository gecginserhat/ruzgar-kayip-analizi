"""
Adım 5 — Sunum (docs/sunum.pptx), python-pptx ile 7 slayt.
Her slayt tek mesaj; tüm rakamlar outputs/sonuclar.json'dan.
"""
import sys
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ortak import KOK, SONUC_JSON, tr, yuzde, json_oku, ek_duzelt  # noqa: E402

S = json_oku(SONUC_JSON)
E, K, Q, P = S["esikler"], S["kpi"], S["kalite"], S["parametreler"]
PO, DO = S["pareto_ozet"], S["durus_olaylari"]
ON = S["onerilen"]
SC = {s["kod"]: s for s in S["senaryolar"]}

# Palet: siyah (baskın zemin), sarı (vurgu ve düşük performans kaybı), gri tonları (referans ve duruş)
SIYAH = RGBColor(0x14, 0x14, 0x14)
KART = RGBColor(0x23, 0x23, 0x23)
KART2 = RGBColor(0x30, 0x30, 0x30)
SARI = RGBColor(0xFF, 0xC2, 0x1A)
SARI_KOYU_ZEMIN = RGBColor(0x3A, 0x32, 0x14)   # önerilen sütun vurgusu
LACI = RGBColor(0xF2, 0xF2, 0xF2)               # vurgulu metin (koyu zeminde açık)
MAVI = SARI                                     # vurgu rengi
GRI = RGBColor(0x6E, 0x6E, 0x6E)
ACIK_GRI = RGBColor(0xC8, 0xC8, 0xC8)
ZEMIN = KART
METIN = RGBColor(0xED, 0xED, 0xED)
METIN2 = RGBColor(0xA6, 0xA6, 0xA6)
KOYU_METIN = RGBColor(0x3A, 0x3A, 0x3A)        # sarı zemin üstü ikincil metin
BEYAZ = RGBColor(0xFF, 0xFF, 0xFF)
BASLIK_FONT, GOVDE_FONT = "Cambria", "Calibri"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BOS = prs.slide_layouts[6]


def t(s):
    return ek_duzelt(s)


def metin(slayt, x, y, w, h, parcalar, boyut=16, renk=METIN, kalin=False, font=GOVDE_FONT,
          hiza=PP_ALIGN.LEFT, dikey=MSO_ANCHOR.TOP, satir_arasi=None, ad=None):
    """parcalar: str veya [(metin, {opsiyon})] paragraf listesi"""
    kutu = slayt.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if ad:
        kutu.name = ad
    tf = kutu.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0)
    tf.margin_top = tf.margin_bottom = Inches(0)
    tf.vertical_anchor = dikey
    if isinstance(parcalar, str):
        parcalar = [[(parcalar, {})]]
    for i, paragraf in enumerate(parcalar):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = hiza
        if satir_arasi:
            p.space_after = Pt(satir_arasi)
        for yazi, op in paragraf:
            r = p.add_run()
            r.text = t(yazi)
            r.font.name = op.get("font", font)
            r.font.size = Pt(op.get("boyut", boyut))
            r.font.bold = op.get("kalin", kalin)
            r.font.italic = op.get("italik", False)
            r.font.color.rgb = op.get("renk", renk)
    return kutu


def kutu(slayt, x, y, w, h, dolgu, sekil=MSO_SHAPE.ROUNDED_RECTANGLE, cizgi=None, ad=None):
    s = slayt.shapes.add_shape(sekil, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = dolgu
    if cizgi:
        s.line.color.rgb = cizgi
        s.line.width = Pt(1)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    if sekil == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = 0.08
    if ad:
        s.name = ad
    return s


def zemin(slayt, renk):
    bg = slayt.background.fill
    bg.solid()
    bg.fore_color.rgb = renk


def baslik(slayt, yazi, alt=None, koyu=False):
    metin(slayt, 0.6, 0.4, 12.1, 0.95, yazi, boyut=26, kalin=True, font=BASLIK_FONT,
          renk=METIN, dikey=MSO_ANCHOR.TOP, ad="Başlık")
    if alt:
        metin(slayt, 0.6, 1.5, 12.1, 0.4, alt, boyut=15, renk=METIN2,
              ad="Alt başlık")


def dipnot(slayt, yazi, koyu=False, renk=None):
    metin(slayt, 0.6, 6.95, 12.1, 0.3, yazi, boyut=10, renk=renk or METIN2,
          ad="Dipnot")


def stat(slayt, x, y, w, sayi, etiket, renk=LACI, boyut=40, etiket_renk=METIN2):
    metin(slayt, x, y, w, 0.75, sayi, boyut=boyut, kalin=True, renk=renk, font=BASLIK_FONT)
    metin(slayt, x, y + 0.8, w, 0.6, etiket, boyut=13, renk=etiket_renk)


def grafik_sade(chart, legend=True):
    chart.font.name = GOVDE_FONT
    chart.font.size = Pt(11)
    chart.font.color.rgb = METIN2
    chart.has_legend = legend
    if legend:
        chart.legend.position = XL_LEGEND_POSITION.TOP
        chart.legend.include_in_layout = False
        chart.legend.font.size = Pt(11)
    va = chart.value_axis
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = RGBColor(0x33, 0x33, 0x33)
    va.format.line.fill.background()
    va.tick_labels.font.size = Pt(10)
    ca = chart.category_axis
    ca.format.line.color.rgb = GRI
    ca.tick_labels.font.size = Pt(10)
    ca.has_major_gridlines = False


# =============================================================================
# 1. KAPAK
# =============================================================================
s1 = prs.slides.add_slide(BOS)
zemin(s1, SARI)
metin(s1, 0.8, 0.8, 8, 0.4, "İŞ ANALİZİ PORTFÖY PROJESİ · ENERJİ", boyut=13, kalin=True,
      renk=SIYAH)
metin(s1, 0.8, 1.4, 11.5, 1.9, "Rüzgar türbininde kaybolan üretimi TL'ye çevirmek ve bakım sürecini yeniden tasarlamak",
      boyut=40, kalin=True, font=BASLIK_FONT, renk=SIYAH)
metin(s1, 0.8, 3.45, 11, 0.5, f"Tek türbin · Türkiye · 2018 · nominal {tr(E['nominal_mw'], 1)} MW · 10 dakikalık SCADA + EPİAŞ saatlik PTF",
      boyut=16, renk=KOYU_METIN)
# Kapakta üç anahtar rakam
for i, (sayi, et) in enumerate([
    (yuzde(K["net_acik_oran"]), "teorik üretimin altında"),
    (f"{tr(K['kayip_tl'])} TL", f"brüt kayıp ({tr(K['kayip_mwh'])} MWh)"),
    (f"{tr(ON['onlenebilir_tl'])} TL", "yılda önlenebilir (baz senaryo)"),
]):
    x = 0.8 + i * 4.0
    kutu(s1, x, 4.55, 3.7, 1.65, SIYAH, ad=f"Rakam kartı {i + 1}")
    metin(s1, x + 0.3, 4.75, 3.2, 0.7, sayi, boyut=30, kalin=True, font=BASLIK_FONT, renk=SARI)
    metin(s1, x + 0.3, 5.5, 3.2, 0.5, et, boyut=13, renk=ACIK_GRI)
dipnot(s1, "Veri: Kaggle Wind Turbine SCADA Dataset (T1.csv) · EPİAŞ Şeffaflık Platformu PTF 2018", renk=KOYU_METIN)
s1.notes_slide.notes_text_frame.text = t(
    "Bu sunum tek bir soruya cevap veriyor: türbin 2018'de ne kadar kaybetti, bunun ne kadarı daha iyi bir "
    "bakım süreciyle önlenebilir? Üç rakam: teorik üretimin altında kalma oranı, kaybın TL karşılığı ve "
    "önerilen alarm kuralıyla önlenebilecek tutar.")

# =============================================================================
# 2. PROBLEM
# =============================================================================
s2 = prs.slides.add_slide(BOS)
zemin(s2, SIYAH)
baslik(s2, "Türbin ne kadar ürettiğini biliyor, ne kadar üretmesi gerektiğini bilmiyor",
       "Üretim üretici güç eğrisiyle karşılaştırılmadığı için kayıp hem görünmüyor hem de fiyatlanmıyor")
sorunlar = [
    ("1", "Düşük performans izlenmiyor",
     f"Türbin durmadan eğrinin altında çalıştığında alarm yok. Bu, brüt kaybın {yuzde(K['dusuk_perf_pay'])}'i."),
    ("2", "Uzun duruşlar geç fark ediliyor",
     f"En büyük duruş {tr(DO['en_buyuk5'][0]['sure_saat'], 1)} saat sürdü; ortalama rüzgar "
     f"{tr(DO['en_buyuk5'][0]['ort_ruzgar'], 1)} m/s iken."),
    ("3", "Kayıp TL hesaplanmıyor",
     "Bakım önceliği maliyetle sıralanamıyor; ticaret ekibi duruşu geç öğreniyor."),
]
for i, (no, bas, acik) in enumerate(sorunlar):
    y = 2.2 + i * 1.5
    daire = kutu(s2, 0.6, y, 0.7, 0.7, SARI if i < 2 else KART2, sekil=MSO_SHAPE.OVAL, ad=f"Numara {no}")
    metin(s2, 0.6, y, 0.7, 0.7, no, boyut=20, kalin=True, renk=SIYAH if i < 2 else SARI, hiza=PP_ALIGN.CENTER, dikey=MSO_ANCHOR.MIDDLE)
    metin(s2, 1.6, y - 0.02, 6.3, 0.45, bas, boyut=20, kalin=True, renk=LACI)
    metin(s2, 1.6, y + 0.48, 6.3, 0.8, acik, boyut=15, renk=METIN)
# Sağ panel: iş sorusu
kutu(s2, 8.5, 2.1, 4.25, 4.45, ZEMIN, ad="İş sorusu paneli")
metin(s2, 8.85, 2.4, 3.6, 0.4, "İŞ SORUSU", boyut=12, kalin=True, renk=MAVI)
metin(s2, 8.85, 2.85, 3.6, 3.4,
      [[("Türbin 2018'de teorik üretimin ne kadar altında kaldı?", {})],
       [("Bu kaç MWh ve kaç TL kayıp?", {})],
       [("Bunun ne kadarı daha iyi bir bakım süreciyle önlenebilir?", {"kalin": True})]],
      boyut=18, renk=LACI, font=BASLIK_FONT, satir_arasi=14)
dipnot(s2, "Varsayım: AS-IS süreç tipik santral uygulamasına göre çizildi; paydaş görüşmeleriyle doğrulanmalı.")
s2.notes_slide.notes_text_frame.text = t(
    f"Üç sorun var. Birincisi en büyüğü: kaybın {yuzde(K['dusuk_perf_pay'])}'i türbin çalışırken oluşuyor ve bugün hiçbir "
    "alarm bunu yakalamıyor. İkincisi uzun duruşlar. Üçüncüsü kaybın parasal karşılığının bilinmemesi.")

# =============================================================================
# 3. BULGULAR
# =============================================================================
s3 = prs.slides.add_slide(BOS)
zemin(s3, SIYAH)
baslik(s3, f"Türbin teorik üretimin {yuzde(K['net_acik_oran'])} altında kaldı: {tr(K['kayip_mwh'])} MWh = {tr(K['kayip_tl'])} TL",
       "Kayıp her 10 dakika için teorik ve gerçek üretim farkı × o saatin PTF'si olarak hesaplandı")
statlar = [
    (yuzde(K["performans_orani"]), "performans oranı\n(gerçek / teorik)", LACI),
    (yuzde(K["kapasite_faktoru"]), "kapasite faktörü", LACI),
    (f"{tr(K['durus_saat'])} sa", f"duruş · kullanılabilirlik {yuzde(K['kullanilabilirlik'])}", MAVI),
    (f"{tr(K['kayip_birim_deger'])} TL", "kaybın MWh başına değeri", LACI),
]
for i, (sayi, et, renk) in enumerate(statlar):
    x = 0.6 + (i % 2) * 2.75
    y = 2.15 + (i // 2) * 2.15
    kutu(s3, x, y, 2.5, 1.9, ZEMIN, ad=f"KPI {i + 1}")
    metin(s3, x + 0.25, y + 0.25, 2.1, 0.7, sayi, boyut=30, kalin=True, font=BASLIK_FONT, renk=renk)
    metin(s3, x + 0.25, y + 1.0, 2.1, 0.8, et, boyut=13, renk=METIN2)

# Şelale (gizli tabanlı yığılmış sütun)
kat = ["Teorik", "Duruş", "Düşük perf.", "Teorik üstü", "Gerçek"]
teorik, durus, dusuk, fazla, uretim = (K["teorik_mwh"], K["durus_kaybi_mwh"], K["dusuk_perf_kaybi_mwh"],
                                       K["fazla_uretim_mwh"], K["uretim_mwh"])
taban = [0, teorik - durus, teorik - durus - dusuk, teorik - K["kayip_mwh"], 0]
deger = [teorik, durus, dusuk, fazla, uretim]
cd = CategoryChartData()
cd.categories = kat
cd.add_series("taban", taban)
cd.add_series("değer", deger)
gf = s3.shapes.add_chart(XL_CHART_TYPE.COLUMN_STACKED, Inches(6.3), Inches(2.15), Inches(6.45), Inches(4.6), cd)
gf.name = "Kayıp şelalesi"
ch = gf.chart
grafik_sade(ch, legend=False)
ch.plots[0].gap_width = 60
ch.plots[0].overlap = 100
taban_s, deger_s = ch.series[0], ch.series[1]
taban_s.format.fill.background()
taban_s.format.line.fill.background()
renkler = [GRI, ACIK_GRI, SARI, METIN2, GRI]
for i, r in enumerate(renkler):
    pt = deger_s.points[i]
    pt.format.fill.solid()
    pt.format.fill.fore_color.rgb = r
    pt.data_label.has_text_frame = True
    on = "−" if i in (1, 2) else ("+" if i == 3 else "")
    pt.data_label.text_frame.text = on + tr(deger[i])
    pt.data_label.position = XL_LABEL_POSITION.INSIDE_END
    pt.data_label.font.size = Pt(11)
    pt.data_label.font.bold = True
    pt.data_label.font.color.rgb = SIYAH if i in (1, 2) else (METIN if i == 3 else BEYAZ)
va = ch.value_axis
va.minimum_scale = 9000
va.maximum_scale = 13000
va.tick_labels.number_format = '#,##0'
va.tick_labels.number_format_is_linked = False
ch.has_title = True
ch.chart_title.text_frame.text = "MWh (eksen 9.000'den başlar)"
ch.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(11)
ch.chart_title.text_frame.paragraphs[0].runs[0].font.color.rgb = METIN2
ch.chart_title.text_frame.paragraphs[0].runs[0].font.bold = False
dipnot(s3, f"Varsayım: eksik {tr(Q['eksik_saat'], 1)} saatlik SCADA verisi analiz dışı → kayıp alt sınırdır. "
           f"Nominal güç {tr(E['nominal_kw'])} kW verideki en yüksek üretimden ({tr(E['maks_uretim_kw'], 1)} kW) çıkarıldı.")
s3.notes_slide.notes_text_frame.text = t(
    f"Teorik üretim {tr(teorik, 1)} MWh, gerçekleşen {tr(uretim, 1)} MWh. Brüt kayıp {tr(K['kayip_mwh'], 1)} MWh; "
    f"bunun {tr(durus, 1)} MWh'ı duruş, {tr(dusuk, 1)} MWh'ı düşük performans. {tr(fazla, 1)} MWh teorik üstü üretim "
    "kayıptan mahsup edilmedi. Şelalenin ekseni 9.000 MWh'tan başlıyor ki kayıp kalemleri okunabilsin.")

# =============================================================================
# 4. KAYIP ANALİZİ (grafikli)
# =============================================================================
s4 = prs.slides.add_slide(BOS)
zemin(s4, SIYAH)
ay3 = PO["ay_ilk3"]
baslik(s4, f"Kaybın {yuzde(K['dusuk_perf_pay'], 0)}'i türbin çalışırken oluşuyor; duruşlar ise birkaç büyük olayda toplanıyor",
       "Aylık kayıp, büyükten küçüğe (Pareto) — üstteki etiket kümülatif pay")
pa = S["pareto_ay"]
aylik = {a["ay"]: a for a in S["aylik"]}
cd = CategoryChartData()
cd.categories = [r["etiket"][:3] for r in pa]
cd.add_series("Duruş kaybı (MWh)", [aylik[r["etiket"]]["durus_kaybi_mwh"] for r in pa])
cd.add_series("Düşük performans kaybı (MWh)", [aylik[r["etiket"]]["dusuk_perf_kaybi_mwh"] for r in pa])
gf = s4.shapes.add_chart(XL_CHART_TYPE.COLUMN_STACKED, Inches(0.6), Inches(2.1), Inches(8.2), Inches(4.7), cd)
gf.name = "Aylık kayıp Pareto"
ch = gf.chart
grafik_sade(ch)
ch.plots[0].gap_width = 55
ch.plots[0].overlap = 100
ch.series[0].format.fill.solid(); ch.series[0].format.fill.fore_color.rgb = ACIK_GRI
ch.series[1].format.fill.solid(); ch.series[1].format.fill.fore_color.rgb = SARI
for i, r in enumerate(pa):  # kümülatif payı üst serinin etiketine yaz
    pt = ch.series[1].points[i]
    pt.data_label.has_text_frame = True
    pt.data_label.text_frame.text = t(yuzde(r["kumulatif_pay"], 0))
    pt.data_label.position = XL_LABEL_POSITION.INSIDE_END
    pt.data_label.font.size = Pt(10)
    pt.data_label.font.color.rgb = SIYAH
ch.value_axis.tick_labels.number_format = '#,##0'
ch.value_axis.tick_labels.number_format_is_linked = False
# Sağ: yorum kartları
kartlar = [
    (yuzde(PO["ay_ilk3_pay"], 0), f"kayıp üç ayda: {', '.join(ay3)}"),
    (yuzde(DO["en_buyuk5_pay"], 0), f"duruş kaybı yalnızca 5 olaydan ({tr(DO['en_buyuk5_saat'])} saat)"),
    (yuzde(PO["ruzgar_ilk3_pay"], 0), f"kayıp {', '.join(r.replace(' m/s', '') for r in PO['ruzgar_ilk3'])} m/s rüzgarda: eğrinin dik bölgesi"),
]
for i, (sayi, et) in enumerate(kartlar):
    y = 2.15 + i * 1.55
    kutu(s4, 9.15, y, 3.6, 1.4, ZEMIN, ad=f"Bulgu kartı {i + 1}")
    metin(s4, 9.4, y + 0.18, 3.2, 0.6, sayi, boyut=28, kalin=True, font=BASLIK_FONT, renk=MAVI if i == 1 else LACI)
    metin(s4, 9.4, y + 0.8, 3.2, 0.55, et, boyut=13, renk=METIN2)
d1 = DO["en_buyuk5"][0]
dipnot(s4, f"En büyük duruş: {d1['baslangic']} – {d1['bitis']}, {tr(d1['sure_saat'], 1)} saat, {tr(d1['kayip_mwh'], 1)} MWh. "
           f"Kaybın %80'i için {PO['ay_80_icin_n']} ay gerekiyor: kayıp yıla yayılmış, tek bir mevsim sorunu değil.")
s4.notes_slide.notes_text_frame.text = t(
    f"Mavi duruş, turuncu düşük performans. Ocak'ta duruş baskın — tek bir {tr(d1['sure_saat'], 1)} saatlik olay var. Diğer aylarda "
    "turuncu baskın: türbin çalışıyor ama eğrinin altında. Bu kayıp bugün hiçbir alarmla yakalanmıyor.")

# =============================================================================
# 5. ÖNERİ (TO-BE)
# =============================================================================
s5 = prs.slides.add_slide(BOS)
zemin(s5, SIYAH)
baslik(s5, f"Öneri: teorik eğriye dayalı alarm ve {P['baz_mudahale_saat']} saat içinde müdahale",
       f"Kural ({S['onerilen_senaryo']}): art arda 1 saat boyunca üretim < teorik × %{tr(ON['esik'] * 100)} "
       f"(teorik ≥ {tr(P['alarm_min_teorik_kw'])} kW iken)")
adimlar = [
    ("SCADA", "10 dk veri teorik eğriyle karşılaştırılır"),
    ("Alarm", "Tahmini kayıp TL/saat ile mobil bildirim"),
    ("Triyaj", "Nöbetçi 30 dk içinde uzaktan değerlendirir"),
    ("Müdahale", f"Uzaktan reset veya iş emri; saha ≤ {P['baz_mudahale_saat']} saat"),
    ("Kapanış", "Kök neden kodu zorunlu; aylık kayıp raporu"),
]
gen = 2.25
for i, (bas, acik) in enumerate(adimlar):
    x = 0.6 + i * (gen + 0.25)
    kutu(s5, x, 2.3, gen, 2.1, ZEMIN, ad=f"Adım {i + 1}")
    kutu(s5, x + 0.25, 2.5, 0.55, 0.55, SARI, sekil=MSO_SHAPE.OVAL, ad=f"Adım no {i + 1}")
    metin(s5, x + 0.25, 2.5, 0.55, 0.55, str(i + 1), boyut=16, kalin=True, renk=SIYAH,
          hiza=PP_ALIGN.CENTER, dikey=MSO_ANCHOR.MIDDLE)
    metin(s5, x + 0.25, 3.2, gen - 0.45, 0.4, bas, boyut=17, kalin=True, renk=LACI)
    metin(s5, x + 0.25, 3.62, gen - 0.45, 0.75, acik, boyut=13, renk=METIN)
    if i < len(adimlar) - 1:
        ok = s5.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + gen + 0.03), Inches(3.22), Inches(0.19), Inches(0.26))
        ok.fill.solid(); ok.fill.fore_color.rgb = GRI; ok.line.fill.background()
# Alt: neden S2 — üç rakam
metin(s5, 0.6, 4.8, 12, 0.4, f"Neden {S['onerilen_senaryo']}? Yıllık simülasyon (2018 verisi)", boyut=15, kalin=True, renk=LACI)
for i, (sayi, et) in enumerate([
    (tr(ON["alarm"]), f"alarm/yıl (ayda ≈{tr(ON['alarm_ayda'], 0)})"),
    (f"{tr(ON['erken_yakalanan_mwh'])} MWh", "kayıp alarm anında yakalanır"),
    (yuzde(ON["kendiliginden_duzelen_oran"], 0), "1 saatte kendiliğinden düzelen alarm"),
    (f"{tr(SC['S3']['alarm'])} alarm", f"S3 (%80) ile: alarm yorgunluğu riski"),
]):
    x = 0.6 + i * 3.1
    metin(s5, x, 5.3, 2.9, 0.6, sayi, boyut=26, kalin=True, font=BASLIK_FONT, renk=GRI if i == 3 else SARI)
    metin(s5, x, 5.95, 2.9, 0.5, et, boyut=13, renk=METIN2)
dipnot(s5, "Varsayım: alarm eşiği, süre ve müdahale hedefi bakım ekibiyle birlikte gölge modda doğrulanacak.")
s5.notes_slide.notes_text_frame.text = t(
    f"Üç eşik denendi: %10, %50, %80. %10 yalnızca tam duruşu yakalıyor. %80 {tr(SC['S3']['alarm'])} alarm üretiyor ve "
    f"bunların {yuzde(SC['S3']['kendiliginden_duzelen_oran'], 0)}'i kendiliğinden düzeliyor. %50 dengeli: "
    f"{tr(ON['alarm'])} alarm, {tr(ON['erken_yakalanan_mwh'], 1)} MWh erken yakalanan kayıp.")

# =============================================================================
# 6. İŞ GEREKÇESİ
# =============================================================================
s6 = prs.slides.add_slide(BOS)
zemin(s6, SIYAH)
baslik(s6, f"{S['onerilen_senaryo']} kuralı yılda {tr(ON['onlenebilir_tl'])} TL kaybı önler; en hassas değişken müdahale süresi",
       f"Baz: {P['baz_mudahale_saat']} saat müdahale, alarm sonrası kaybın {yuzde(P['baz_basari'], 0)}'i giderilir · 2018 PTF fiyatları")
# Sol: senaryo karşılaştırma tablosu
satirlar = [["", "S1 · %10", "S2 · %50", "S3 · %80"],
            ["Alarm / yıl"] + [tr(SC[k]["alarm"]) for k in ("S1", "S2", "S3")],
            ["Kendiliğinden düzelen"] + [yuzde(SC[k]["kendiliginden_duzelen_oran"], 0) for k in ("S1", "S2", "S3")],
            ["Önlenebilir MWh"] + [tr(SC[k]["onlenebilir_mwh"], 1) for k in ("S1", "S2", "S3")],
            ["Önlenebilir TL"] + [tr(SC[k]["onlenebilir_tl"]) for k in ("S1", "S2", "S3")],
            ["Alarm başına TL"] + [tr(SC[k]["alarm_basi_onlenebilir_tl"]) for k in ("S1", "S2", "S3")]]
tb = s6.shapes.add_table(len(satirlar), 4, Inches(0.6), Inches(2.15), Inches(6.2), Inches(3.3)).table
tb.columns[0].width = Inches(2.3)
for j in range(1, 4):
    tb.columns[j].width = Inches(1.3)
for i, sat in enumerate(satirlar):
    for j, deger in enumerate(sat):
        c = tb.cell(i, j)
        c.text = t(deger)
        p = c.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.RIGHT
        r = p.runs[0] if p.runs else p.add_run()
        r.font.name = GOVDE_FONT
        r.font.size = Pt(14)
        onerilen_sutun = (j == 2)
        r.font.bold = (i == 0) or (onerilen_sutun and i == 4)
        r.font.color.rgb = SIYAH if (i == 0 and onerilen_sutun) else (SARI if (onerilen_sutun and i == 4) else METIN)
        c.fill.solid()
        c.fill.fore_color.rgb = (MAVI if (i == 0 and onerilen_sutun) else
                                 SARI_KOYU_ZEMIN if onerilen_sutun else
                                 KART2 if i == 0 else KART)
        c.margin_left = c.margin_right = Inches(0.12)
metin(s6, 0.6, 5.65, 6.2, 0.9,
      [[("Maliyet verisi yok, rakam uydurulmadı. Karar kuralı: ", {"kalin": True}),
        (f"TO-BE'nin yıllık maliyeti {tr(ON['onlenebilir_tl'])} TL'yi (kötümser: {tr(S['duyarlilik_min_tl'])} TL) aşmamalı.", {})]],
      boyut=14, renk=METIN)
# Sağ: duyarlılık (yatay çubuk — düşük/yüksek)
tor = S["tornado"]
cd = CategoryChartData()
cd.categories = [x["degisken"].split(" (")[0] for x in tor][::-1]
cd.add_series("Kötümser", [x["dusuk_tl"] for x in tor][::-1])
cd.add_series("İyimser", [x["yuksek_tl"] for x in tor][::-1])
gf = s6.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(7.2), Inches(2.15), Inches(5.55), Inches(3.45), cd)
gf.name = "Duyarlılık"
ch = gf.chart
grafik_sade(ch)
ch.plots[0].gap_width = 70
ch.plots[0].overlap = -10
ch.series[0].format.fill.solid(); ch.series[0].format.fill.fore_color.rgb = GRI
ch.series[1].format.fill.solid(); ch.series[1].format.fill.fore_color.rgb = SARI
ch.plots[0].has_data_labels = True
dl = ch.plots[0].data_labels
dl.number_format = '#,##0'
dl.number_format_is_linked = False
dl.font.size = Pt(10)
dl.font.color.rgb = METIN2
dl.position = XL_LABEL_POSITION.OUTSIDE_END
ch.value_axis.tick_labels.number_format = '#,##0'
ch.value_axis.tick_labels.number_format_is_linked = False
ch.value_axis.maximum_scale = 90000
ch.value_axis.minimum_scale = 0
tor_aciklama = " · ".join(f"{x['degisken'].split(' (')[0]}: {x['degisken'].split('(')[1].rstrip(')')}" for x in tor)
metin(s6, 7.2, 5.7, 5.55, 0.9, f"Önlenebilir TL, diğer değişkenler bazda. Aralıklar — {tor_aciklama}",
      boyut=11, renk=METIN2)
dipnot(s6, f"Duyarlılık ızgarası (müdahale 1–24 saat × giderme %50–%100): {tr(S['duyarlilik_min_tl'])} – {tr(S['duyarlilik_maks_tl'])} TL/yıl.")
s6.notes_slide.notes_text_frame.text = t(
    f"S2 alarm başına {tr(ON['alarm_basi_onlenebilir_tl'])} TL değer üretiyor. Müdahale süresi 24 saatten 1 saate inerse "
    f"önlenebilir kayıp {tr(tor[0]['dusuk_tl'])} TL'den {tr(tor[0]['yuksek_tl'])} TL'ye çıkıyor; bu, giderme oranı ve fiyattan "
    "daha büyük bir etki. Tutarlar 2018 fiyatlarıyla; güncel PTF ile yeniden ölçeklenmeli.")

# =============================================================================
# 7. KARAR TALEBİ VE SONRAKİ ADIMLAR
# =============================================================================
s7 = prs.slides.add_slide(BOS)
zemin(s7, SIYAH)
baslik(s7, f"Karar talebi: {S['onerilen_senaryo']} kuralı ve {P['baz_mudahale_saat']} saatlik müdahale için 3 aylık pilot",
       "Pilot, iş gerekçesindeki iki varsayımı (müdahale süresi ve giderme payı) gerçek veriyle ölçecek", koyu=True)
adim7 = [
    ("Ay 0", "AS-IS doğrulama", "Bakım ve TEİAŞ talimat kayıtlarını al; mevcut müdahale süresini ölç"),
    ("Ay 1", "Gölge mod", f"{S['onerilen_senaryo']} alarmları üretilir, aksiyon alınmaz; gerçek gereksiz alarm oranı ölçülür"),
    ("Ay 2–3", "Pilot", f"Mobil bildirim + iş emri + ≤ {P['baz_mudahale_saat']} saat müdahale hedefi"),
    ("Ay 4", "Karar", "Güncel PTF ile iş gerekçesi yenilenir; yaygınlaştırma kararı"),
]
for i, (zaman, bas, acik) in enumerate(adim7):
    x = 0.6 + i * 3.1
    kutu(s7, x, 2.35, 2.85, 2.75, KART, ad=f"Adım {i + 1}")
    metin(s7, x + 0.25, 2.55, 2.4, 0.35, zaman.upper(), boyut=12, kalin=True, renk=SARI)
    metin(s7, x + 0.25, 2.95, 2.4, 0.45, bas, boyut=20, kalin=True, font=BASLIK_FONT, renk=BEYAZ)
    metin(s7, x + 0.25, 3.5, 2.4, 1.5, acik, boyut=14, renk=ACIK_GRI)
metin(s7, 0.6, 5.5, 12.1, 0.95,
      [[("Başarı ölçütleri: ", {"kalin": True, "renk": SARI}),
        (f"alarm→müdahale ≤ {P['baz_mudahale_saat']} saat · kendiliğinden düzelen alarm ≤ %50 · "
         f"önlenebilir kayıp ölçümü baz senaryoya ({tr(ON['onlenebilir_tl'])} TL/yıl) göre raporlanır", {})]],
      boyut=16, renk=ACIK_GRI)
dipnot(s7, f"Açık sorular: eksik SCADA saatlerinin nedeni · YEKDEM mi PTF mi · ≈{tr(S['tavan']['medyan_kw'])} kW tavanın nedeni · maliyet verileri",
       koyu=True)
s7.notes_slide.notes_text_frame.text = t(
    "Talep büyük bir yatırım değil, ölçüm: üç aylık pilot. Pilot, iş gerekçesindeki iki kritik varsayımı gerçek "
    "veriyle değiştirecek. Sonunda güncel fiyatlarla yeniden hesaplayıp yaygınlaştırma kararını vereceğiz.")

cikti = KOK / "docs" / "sunum.pptx"
prs.save(cikti)
print("Yazıldı:", cikti)
