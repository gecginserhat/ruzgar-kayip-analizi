"""Ortak yollar, sabitler ve Türkçe sayı biçimlendirme yardımcıları."""
from pathlib import Path
import json

KOK = Path(__file__).resolve().parents[1]
VERI = KOK / "data"
ISLENMIS = VERI / "processed"
CIKTI = KOK / "outputs"
GRAFIK = CIKTI / "charts"
SONUC_JSON = CIKTI / "sonuclar.json"
ESIK_JSON = ISLENMIS / "esikler.json"

# Grafik paleti (dataviz referans paleti, açık tema)
RENK = {
    "seri1": "#257de0",   # gerçekleşen üretim / duruş kaybı
    "seri2": "#f47230",   # düşük performans kaybı
    "seri3": "#00b894",
    "notr": "#9c9c9c",    # teorik (referans)
    "notr_acik": "#d9d9d9",
    "metin": "#191919",
    "metin2": "#666666",
    "izgara": "#ececec",
    "kritik": "#dc3c3d",
}

AY_ADLARI = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
             "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]


def tr(x, ondalik=0):
    """Türkçe sayı biçimi: binlik nokta, ondalık virgül. 1234567.8 -> '1.234.567,8'"""
    s = f"{x:,.{ondalik}f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def yuzde(x, ondalik=1):
    """0.1234 -> '%12,3'"""
    return "%" + tr(x * 100, ondalik)


# ----------------------------------------------------------------------------
# Sayıdan sonra gelen Türkçe ekleri okunuşa göre düzeltme
# ("%71,4'i" -> "%71,4'ü", "%28,6'i" -> "%28,6'sı", "261'e" -> "261'e")
# ----------------------------------------------------------------------------
import re as _re

_BIRLER = ["sıfır", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"]
_ONLAR = ["", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"]
_UNLU = "aıoueiöü"
_SERT = "çfhkpsşt"


def _son_kelime(sayi):
    s = sayi.lstrip("%")
    if ":" in s:
        s = s.split(":")[1]
    if "," in s:
        n = int(s.split(",")[1] or 0)
    else:
        n = int(s.replace(".", ""))
    if n == 0:
        return "sıfır"
    if n % 10:
        return _BIRLER[n % 10]
    if (n // 10) % 10:
        return _ONLAR[(n // 10) % 10]
    if (n // 100) % 10:
        return "yüz"
    if (n // 1000) % 1000:
        return "bin"
    return "milyon"


def _ek_uret(kelime, tur):
    son_unlu = [c for c in kelime if c in _UNLU][-1]
    unluyle_biter = kelime[-1] in _UNLU
    i4 = {"a": "ı", "ı": "ı", "o": "u", "u": "u", "e": "i", "i": "i", "ö": "ü", "ü": "ü"}[son_unlu]
    a2 = "a" if son_unlu in "aıou" else "e"
    if tur.startswith("iyelik"):
        ek = ("s" if unluyle_biter else "") + i4
        if tur == "iyelik_tamlayan":
            ek += "n" + i4 + "n"
        elif tur == "iyelik_belirtme":
            ek += "n" + i4
        return ek
    if tur == "yonelme":
        return ("y" if unluyle_biter else "") + a2
    if tur == "bulunma":
        return ("t" if kelime[-1] in _SERT else "d") + a2
    if tur == "ek_fiil":
        return ("t" if kelime[-1] in _SERT else "d") + i4 + "r"
    if tur == "tamlayan":
        return ("n" if unluyle_biter else "") + i4 + "n"
    return ""


_EK_TURU = [
    (r"(?:s?[iıuü]n[iıuü]n)", "iyelik_tamlayan"),
    (r"(?:s?[iıuü]n[iıuü])", "iyelik_belirtme"),
    (r"(?:[dt][iıuü]r)", "ek_fiil"),
    (r"(?:y?[ae])", "yonelme"),
    (r"(?:[dt][ae])", "bulunma"),
    (r"(?:s?[iıuü])", "iyelik"),
]
_EK_DESEN = _re.compile(
    r"(%?\d[\d.]*(?:,\d+)?(?::\d\d)?)'(" + "|".join(d for d, _ in _EK_TURU) + r")(?![a-zçğıöşü])")


def ek_duzelt(metin):
    def degistir(m):
        sayi, ek = m.group(1), m.group(2)
        for desen, tur in _EK_TURU:
            if _re.fullmatch(desen, ek):
                return f"{sayi}'{_ek_uret(_son_kelime(sayi), tur)}"
        return m.group(0)
    return _EK_DESEN.sub(degistir, metin)


def json_yaz(yol, veri):
    yol.parent.mkdir(parents=True, exist_ok=True)
    with open(yol, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=2, default=float)


def json_oku(yol):
    with open(yol, encoding="utf-8") as f:
        return json.load(f)


def grafik_stili():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.edgecolor": RENK["notr_acik"],
        "axes.labelcolor": RENK["metin2"],
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "axes.titlecolor": RENK["metin"],
        "axes.titlelocation": "left",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.grid.axis": "y",
        "axes.axisbelow": True,
        "grid.color": RENK["izgara"],
        "grid.linewidth": 0.8,
        "xtick.color": RENK["metin2"],
        "ytick.color": RENK["metin2"],
        "legend.frameon": False,
        "figure.dpi": 150,
        "savefig.bbox": "tight",
        "savefig.facecolor": "white",
    })
    return plt
