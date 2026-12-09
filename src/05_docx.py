"""
Adım 4b — İş analizi dokümanının Word (.docx) sürümü.
docs/is_analizi_dokumani.md → Mermaid şemaları PNG'ye çevrilir → pandoc → tablo biçimlendirme.
Gerekenler: pandoc, mermaid-cli (mmdc), python-docx.
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor, Cm

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ortak import KOK  # noqa: E402

DOCS = KOK / "docs"
SEMA = DOCS / "semalar"
MD = DOCS / "is_analizi_dokumani.md"
CIKTI = DOCS / "is_analizi_dokumani.docx"

# 1. Mermaid → PNG
pp = Path(tempfile.gettempdir()) / "puppeteer.json"
pp.write_text(json.dumps({"args": ["--no-sandbox", "--disable-setuid-sandbox"]}))
mmdc = shutil.which("mmdc")
for mmd in sorted(SEMA.glob("*.mmd")):
    png = mmd.with_suffix(".png")
    if mmdc:
        subprocess.run([mmdc, "-p", str(pp), "-i", str(mmd), "-o", str(png), "-w", "1600", "-b", "white", "-s", "2"],
                       check=True, capture_output=True)
    elif not png.exists():
        sys.exit("mmdc bulunamadı ve şema PNG'si yok: npm i -g @mermaid-js/mermaid-cli")

# 2. Word için markdown: mermaid blokları → görsel, ilk H1 → kapak başlığı
md = MD.read_text(encoding="utf-8")
semalar = iter(["semalar/as_is.png", "semalar/to_be.png"])
md = re.sub(r"```mermaid\n.*?```", lambda m: f"![]({next(semalar)}){{width=15.5cm}}", md, flags=re.S)
md = re.sub(r"!\[([^\]]*)\]\((\.\./outputs/charts/[^)]+)\)", r"![\1](\2){width=15.5cm}", md)
baslik = re.search(r"^# (.+)$", md, re.M).group(1)
md = md.replace(f"# {baslik}\n", "", 1)
ana, alt = baslik.split(" — ")
# pandoc, paragraftan hemen sonra gelen listeyi tanımaz: araya boş satır koy
md = re.sub(r"(\n[^\n\-|#>\s][^\n]*)\n(- )", r"\1\n\n\2", md)
gecici = DOCS / "_docx_kaynak.md"
gecici.write_text(md, encoding="utf-8")

# 3. Referans stil dosyası
ref = Path(tempfile.gettempdir()) / "referans.docx"
with open(ref, "wb") as fh:
    subprocess.run(["pandoc", "--print-default-data-file", "reference.docx"], check=True, stdout=fh)
r = Document(ref)
LACIVERT = RGBColor(0x0E, 0x3D, 0x7E)
for ad, boyut, renk, kalin in [("Normal", 11, None, False), ("Body Text", 11, None, False),
                               ("First Paragraph", 11, None, False), ("Compact", 10, None, False),
                               ("Title", 22, LACIVERT, True), ("Subtitle", 13, RGBColor(0x66, 0x66, 0x66), False),
                               ("Heading 1", 15, LACIVERT, True), ("Heading 2", 13, LACIVERT, True),
                               ("Heading 3", 11.5, RGBColor(0x19, 0x19, 0x19), True)]:
    try:
        st = r.styles[ad]
    except KeyError:
        continue
    st.font.name = "Calibri"
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri") if st.element.rPr is not None and st.element.rPr.rFonts is not None else None
    st.font.size = Pt(boyut)
    st.font.bold = kalin
    if renk is not None:
        st.font.color.rgb = renk
    if ad.startswith("Heading"):
        st.paragraph_format.space_before = Pt(14 if ad == "Heading 1" else 10)
        st.paragraph_format.space_after = Pt(6)
        st.paragraph_format.keep_with_next = True
for bolum in r.sections:
    bolum.page_width, bolum.page_height = Cm(21), Cm(29.7)
    bolum.left_margin = bolum.right_margin = Cm(2)
    bolum.top_margin = bolum.bottom_margin = Cm(2)
r.save(ref)

# 4. pandoc
subprocess.run(["pandoc", str(gecici), "-o", str(CIKTI), "--reference-doc", str(ref),
                "--resource-path", str(DOCS),                 "-M", f"title={ana}", "-M", f"subtitle={alt}",
                "-M", "lang=tr-TR"], check=True)
gecici.unlink()

# 5. Tablo biçimlendirme: kenarlık, başlık gölgesi, 9 pt
d = Document(CIKTI)


def kenarlik(tablo):
    tblPr = tablo._tbl.tblPr
    eski = tblPr.find(qn("w:tblBorders"))
    if eski is not None:
        tblPr.remove(eski)
    sinir = OxmlElement("w:tblBorders")
    for kenar in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{kenar}")
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), "4")
        e.set(qn("w:space"), "0")
        e.set(qn("w:color"), "BFBFBF")
        sinir.append(e)
    tblPr.append(sinir)


def golge(hucre, renk):
    tcPr = hucre._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), renk)
    tcPr.append(shd)


for t in d.tables:
    kenarlik(t)
    tblPr = t._tbl.tblPr
    for eski in tblPr.findall(qn("w:tblW")) + tblPr.findall(qn("w:tblLayout")):
        tblPr.remove(eski)
    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:w"), "5000")
    tblW.set(qn("w:type"), "pct")
    tblPr.append(tblW)
    lay = OxmlElement("w:tblLayout")
    lay.set(qn("w:type"), "autofit")
    tblPr.append(lay)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, satir in enumerate(t.rows):
        for hucre in satir.cells:
            if i == 0:
                golge(hucre, "E8F1FC")
            for p in hucre.paragraphs:
                p.paragraph_format.space_before = Pt(1)
                p.paragraph_format.space_after = Pt(1)
                for run in p.runs:
                    run.font.size = Pt(9)
                    if i == 0:
                        run.font.bold = True
d.core_properties.title = baslik
d.core_properties.language = "tr-TR"
d.save(CIKTI)

# ZIP klasör girdilerini temizle (bazı bulut editörleri reddediyor)
subprocess.run(["zip", "-d", str(CIKTI), "*/"], capture_output=True)
print("Yazıldı:", CIKTI)
