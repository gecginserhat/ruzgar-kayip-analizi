"""
Adım 6 — Yedek dashboard (outputs/dashboard.html)
Tek dosya, dış kütüphane yok (internet olmadan da açılır). KPI kartları + 4 etkileşimli grafik.
Görünen tüm rakamlar Python'da biçimlendirilip gömülür (dosyalar arası birebir tutarlılık için).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ortak import CIKTI, SONUC_JSON, tr, yuzde, json_oku, ek_duzelt  # noqa: E402

S = json_oku(SONUC_JSON)
E, K, Q, P = S["esikler"], S["kpi"], S["kalite"], S["parametreler"]
ON = S["onerilen"]

kum_ay = {r["etiket"]: yuzde(r["kumulatif_pay"], 0) for r in S["pareto_ay"]}
veri = {
    "aylar": [{
        "kum_mwh": kum_ay[a["ay"]],
        "ay": a["ay"], "kisa": a["ay"][:3],
        "teorik": a["teorik_mwh"], "uretim": a["uretim_mwh"],
        "durus_mwh": a["durus_kaybi_mwh"], "dusuk_mwh": a["dusuk_perf_kaybi_mwh"],
        "durus_tl": a["durus_kaybi_tl"], "dusuk_tl": a["dusuk_perf_kaybi_tl"],
        "f": {"teorik": tr(a["teorik_mwh"], 1), "uretim": tr(a["uretim_mwh"], 1), "po": yuzde(a["performans_orani"]),
              "kayip_mwh": tr(a["kayip_mwh"], 1), "kayip_tl": tr(a["kayip_tl"]),
              "durus_mwh": tr(a["durus_kaybi_mwh"], 1), "dusuk_mwh": tr(a["dusuk_perf_kaybi_mwh"], 1),
              "durus_tl": tr(a["durus_kaybi_tl"]), "dusuk_tl": tr(a["dusuk_perf_kaybi_tl"]),
              "durus_saat": tr(a["durus_saat"], 1), "kf": yuzde(a["kapasite_faktoru"])},
    } for a in S["aylik"]],
    "ruzgar": [{
        "etiket": r["etiket"], "durus": r["durus_kaybi_mwh"], "dusuk": r["dusuk_perf_kaybi_mwh"],
        "f": {"kayip": tr(r["kayip_mwh"], 1), "tl": tr(r["kayip_tl"]), "saat": tr(r["saat"], 1),
              "pay": yuzde(r["pay"]), "kum": yuzde(r["kumulatif_pay"])},
    } for r in S["pareto_ruzgar"]],
    "senaryolar": [{
        "kod": s["kod"], "ad": s["ad"], "alarm": s["alarm"], "kend": s["kendiliginden_duzelen"],
        "onerilen": s["kod"] == S["onerilen_senaryo"],
        "f": {"alarm": tr(s["alarm"]), "kend": tr(s["kendiliginden_duzelen"]),
              "kend_oran": yuzde(s["kendiliginden_duzelen_oran"], 0),
              "erken": tr(s["erken_yakalanan_mwh"], 1), "onl_mwh": tr(s["onlenebilir_mwh"], 1),
              "onl_tl": tr(s["onlenebilir_tl"]), "alarm_basi": tr(s["alarm_basi_onlenebilir_tl"])},
    } for s in S["senaryolar"]],
    "duyarlilik": [{"r": x["mudahale_saat"], "b": x["basari"], "tl": x["onlenebilir_tl"],
                    "f_tl": tr(x["onlenebilir_tl"]), "f_mwh": tr(x["onlenebilir_mwh"], 1)} for x in S["duyarlilik"]],
    "baz": {"r": P["baz_mudahale_saat"], "b": P["baz_basari"]},
    "mudahale": P["mudahale_secenek"], "basari": P["basari_secenek"],
    "basari_f": [yuzde(b, 0) for b in P["basari_secenek"]],
    "kayip_mwh_toplam": K["kayip_mwh"],
}

kpi_kartlar = [
    ("Performans oranı", yuzde(K["performans_orani"]), f"teorik {tr(K['teorik_mwh'], 1)} MWh · gerçek {tr(K['uretim_mwh'], 1)} MWh"),
    ("Brüt kayıp", f"{tr(K['kayip_mwh'], 1)} MWh", f"duruş {yuzde(K['durus_pay'])} · düşük perf. {yuzde(K['dusuk_perf_pay'])}"),
    ("Kayıp TL", f"{tr(K['kayip_tl'])} TL", f"saatlik PTF ile · {tr(K['kayip_birim_deger'], 2)} TL/MWh"),
    ("Kapasite faktörü", yuzde(K["kapasite_faktoru"]), f"nominal {tr(E['nominal_mw'], 1)} MW · veri olan saatler"),
    ("Duruş", f"{tr(K['durus_saat'], 1)} saat", f"kullanılabilirlik {yuzde(K['kullanilabilirlik'])}"),
]
kpi_html = "\n".join(
    f'<div class="kart"><div class="kart-et">{a}</div><div class="kart-deger">{d}</div><div class="kart-alt">{al}</div></div>'
    for a, d, al in kpi_kartlar)

html = f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Rüzgar Türbini Kayıp Dashboard — 2018</title>
<style>
.viz-root {{
  color-scheme: light;
  --surface-0: #f6f7f9; --surface-1: #ffffff; --border: #e4e7eb;
  --text-primary: #191919; --text-secondary: #5f6670; --grid: #ececec;
  --series-1: #257de0; --series-2: #f47230; --ref: #c9cdd2; --accent-bg: #e8f1fc;
}}
@media (prefers-color-scheme: dark) {{
  :root:where(:not([data-theme="light"])) .viz-root {{
    color-scheme: dark;
    --surface-0: #111111; --surface-1: #191919; --border: #2c2c2c;
    --text-primary: #efefef; --text-secondary: #9c9c9c; --grid: #2a2a2a;
    --series-1: #338ced; --series-2: #e76624; --ref: #4a4a4a; --accent-bg: #1b2a3d;
  }}
}}
* {{ box-sizing: border-box; }}
body {{ margin: 0; font-family: "Segoe UI", Calibri, Arial, sans-serif; }}
.viz-root {{ background: var(--surface-0); color: var(--text-primary); min-height: 100vh; padding: 24px 32px 40px; }}
h1 {{ font-size: 22px; margin: 0 0 4px; }}
.alt {{ color: var(--text-secondary); font-size: 13px; margin: 0 0 18px; }}
.kartlar {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 12px; margin-bottom: 16px; }}
.kart {{ background: var(--surface-1); border: 1px solid var(--border); border-radius: 10px; padding: 14px 16px; }}
.kart-et {{ font-size: 12px; color: var(--text-secondary); text-transform: uppercase; letter-spacing: .04em; }}
.kart-deger {{ font-size: 26px; font-weight: 700; margin: 4px 0 2px; font-variant-numeric: tabular-nums; }}
.kart-alt {{ font-size: 12px; color: var(--text-secondary); }}
.filtre {{ display: flex; flex-wrap: wrap; gap: 18px; align-items: center; margin: 4px 0 14px; font-size: 13px; color: var(--text-secondary); }}
.secim {{ display: inline-flex; border: 1px solid var(--border); border-radius: 8px; overflow: hidden; }}
.secim button {{ white-space: nowrap; border: 0; background: var(--surface-1); color: var(--text-primary); padding: 6px 12px; font: inherit; cursor: pointer; }}
.secim button[aria-pressed="true"] {{ background: var(--series-1); color: #fff; }}
.izgara {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(520px, 1fr)); gap: 14px; }}
.panel {{ background: var(--surface-1); border: 1px solid var(--border); border-radius: 10px; padding: 14px 16px 10px; position: relative; }}
.panel h2 {{ font-size: 15px; margin: 0 0 2px; }}
.panel p.not {{ font-size: 12px; color: var(--text-secondary); margin: 0 0 6px; }}
.lejant {{ display: flex; gap: 14px; font-size: 12px; color: var(--text-secondary); margin-bottom: 4px; }}
.lejant span::before {{ content: ""; display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 5px; vertical-align: -1px; background: var(--c); }}
svg {{ width: 100%; height: auto; display: block; overflow: visible; }}
svg text {{ fill: var(--text-secondary); font-size: 11px; font-family: inherit; }}
.ipucu {{ position: fixed; pointer-events: none; background: var(--surface-1); color: var(--text-primary); border: 1px solid var(--border);
  border-radius: 8px; padding: 8px 10px; font-size: 12px; box-shadow: 0 4px 16px rgba(0,0,0,.12); opacity: 0; transition: opacity .08s; z-index: 10; line-height: 1.5; }}
.ipucu b {{ font-size: 13px; }}
.buyuk {{ font-size: 34px; font-weight: 700; font-variant-numeric: tabular-nums; }}
.duyar {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; align-items: start; }}
.duyar label {{ font-size: 12px; color: var(--text-secondary); display: block; margin: 8px 0 4px; }}
.sonuc {{ background: var(--accent-bg); border-radius: 10px; padding: 14px; margin-top: 10px; }}
table {{ border-collapse: collapse; width: 100%; font-size: 12px; font-variant-numeric: tabular-nums; }}
th, td {{ padding: 5px 8px; border-bottom: 1px solid var(--border); text-align: right; }}
th:first-child, td:first-child {{ text-align: left; }}
details {{ margin-top: 14px; background: var(--surface-1); border: 1px solid var(--border); border-radius: 10px; padding: 10px 16px; }}
summary {{ cursor: pointer; font-size: 13px; font-weight: 600; }}
.dipnot {{ font-size: 11px; color: var(--text-secondary); margin-top: 16px; line-height: 1.6; }}
.cubuk:hover, .cubuk.etkin {{ opacity: .8; }}
</style>
</head>
<body>
<div class="viz-root">
  <h1>Rüzgar türbini üretim kaybı — 2018</h1>
  <p class="alt">Tek türbin · 10 dakikalık SCADA ({tr(K['kayit'])} kayıt) × EPİAŞ saatlik PTF · Brüt kayıp = Σ max(teorik − gerçek, 0)</p>

  <div class="kartlar">{kpi_html}</div>

  <div class="filtre">
    <span>Kayıp birimi
      <span class="secim" id="birim"><button aria-pressed="true" data-v="mwh">MWh</button><button aria-pressed="false" data-v="tl">TL</button></span>
    </span>
    <span>Ay sıralaması
      <span class="secim" id="sira"><button aria-pressed="true" data-v="takvim">Takvim</button><button aria-pressed="false" data-v="pareto">Pareto (büyükten küçüğe)</button></span>
    </span>
  </div>

  <div class="izgara">
    <div class="panel">
      <h2>Aylık teorik ve gerçekleşen üretim</h2>
      <p class="not">Çubukların üzerine gelin: performans oranı ve kapasite faktörü</p>
      <div class="lejant"><span style="--c: var(--ref)">Teorik üretim</span><span style="--c: var(--series-1)">Gerçekleşen üretim</span></div>
      <svg id="g1" viewBox="0 0 560 260" role="img" aria-label="Aylık teorik ve gerçekleşen üretim"></svg>
    </div>
    <div class="panel">
      <h2>Aylık kayıp, türe göre</h2>
      <p class="not" id="g2not">Pareto sıralamasında çubuk üstü etiket kümülatif paydır</p>
      <div class="lejant"><span style="--c: var(--series-1)">Duruş kaybı</span><span style="--c: var(--series-2)">Düşük performans kaybı</span></div>
      <svg id="g2" viewBox="0 0 560 260" role="img" aria-label="Aylık kayıp"></svg>
    </div>
    <div class="panel">
      <h2>Kayıp, rüzgar hızı aralığına göre (MWh, Pareto)</h2>
      <p class="not">Kaybın çoğu güç eğrisinin dik olduğu orta rüzgarlarda</p>
      <div class="lejant"><span style="--c: var(--series-1)">Duruş kaybı</span><span style="--c: var(--series-2)">Düşük performans kaybı</span></div>
      <svg id="g3" viewBox="0 0 560 260" role="img" aria-label="Rüzgar aralığına göre kayıp"></svg>
    </div>
    <div class="panel">
      <h2>Bakım alarmı: senaryolar ve önlenebilir kayıp</h2>
      <p class="not">Kural: art arda 1 saat boyunca üretim &lt; teorik × %X (teorik ≥ {tr(P['alarm_min_teorik_kw'])} kW iken)</p>
      <div class="duyar">
        <div>
          <div class="lejant"><span style="--c: var(--series-1)">Süren olay</span><span style="--c: var(--ref)">Kendiliğinden düzelen</span></div>
          <svg id="g4" viewBox="0 0 260 220" role="img" aria-label="Senaryolara göre alarm sayısı"></svg>
        </div>
        <div>
          <label>Alarmdan müdahaleye süre ({ON['kod']})</label>
          <span class="secim" id="mud"></span>
          <label>Müdahaleyle giderilebilen kayıp payı</label>
          <span class="secim" id="bas"></span>
          <div class="sonuc">
            <div class="kart-et">Yıllık önlenebilir kayıp</div>
            <div class="buyuk" id="onl_tl"></div>
            <div class="kart-alt" id="onl_mwh"></div>
          </div>
        </div>
      </div>
    </div>
  </div>

  <details>
    <summary>Tablo görünümü (aylık)</summary>
    <table id="tablo"><thead><tr><th>Ay</th><th>Teorik MWh</th><th>Gerçek MWh</th><th>Perf. oranı</th><th>Duruş kaybı MWh</th><th>Düşük perf. MWh</th><th>Kayıp TL</th><th>Duruş saati</th></tr></thead><tbody></tbody></table>
  </details>

  <p class="dipnot">
    Varsayımlar: teorik güç eğrisi ulaşılabilir üretimdir; kaybedilen enerji saatlik PTF'den satılabilirdi; nominal güç verideki en yüksek
    üretimden ({tr(E['maks_uretim_kw'], 1)} kW) {tr(E['nominal_kw'])} kW alındı; duruş = rüzgar ≥ {tr(E['cutin_gozlenen_ms'], 1)} m/s ve üretim ≤ {tr(E['sifir_uretim_esigi_kw'])} kW;
    eksik {tr(Q['eksik_saat'], 1)} saatlik SCADA verisi analiz dışıdır, kayıplar alt sınırdır. Önlenebilir kayıp = alarmdan seçilen müdahale süresi
    sonrasında süren kaybın seçilen payı (baz: {P['baz_mudahale_saat']} saat, {yuzde(P['baz_basari'], 0)}). Kaynak: Kaggle Wind Turbine SCADA Dataset, EPİAŞ Şeffaflık Platformu.
  </p>
  <div class="ipucu" id="ipucu" role="status"></div>
</div>

<script>
const V = {json.dumps(veri, ensure_ascii=False)};
const durum = {{ birim: "mwh", sira: "takvim", r: V.baz.r, b: V.baz.b }};
const ipucu = document.getElementById("ipucu");
const NS = "http://www.w3.org/2000/svg";
const sayi = new Intl.NumberFormat("tr-TR", {{ maximumFractionDigits: 0 }});

function el(ad, at, ebeveyn) {{
  const e = document.createElementNS(NS, ad);
  for (const k in at) e.setAttribute(k, at[k]);
  if (ebeveyn) ebeveyn.appendChild(e);
  return e;
}}
function goster(ev, html) {{
  ipucu.innerHTML = html; ipucu.style.opacity = 1;
  const x = Math.min(ev.clientX + 14, window.innerWidth - ipucu.offsetWidth - 8);
  ipucu.style.left = x + "px"; ipucu.style.top = (ev.clientY + 14) + "px";
}}
function gizle() {{ ipucu.style.opacity = 0; }}
function guzelUst(m) {{
  const ust = Math.pow(10, Math.floor(Math.log10(m)));
  for (const k of [1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10]) if (k * ust >= m) return k * ust;
  return m;
}}
function eksen(svg, ymax, W, H, sol, alt) {{
  const ust = guzelUst(ymax);
  for (let i = 0; i <= 4; i++) {{
    const v = ust * i / 4, y = H - alt - (H - alt - 10) * i / 4;
    el("line", {{ x1: sol, x2: W - 6, y1: y, y2: y, stroke: "var(--grid)", "stroke-width": 1 }}, svg);
    const t = el("text", {{ x: sol - 6, y: y + 4, "text-anchor": "end" }}, svg); t.textContent = sayi.format(v);
  }}
  return ust;
}}
// Yığılmış / gruplu çubuk çizici. seriler: [{{deger: fn, renk}}], hover: fn(d) -> html, ust_etiket: fn(d) -> metin
function cubukCiz(id, veri, kat, seriler, {{ gruplu = false, hover, ust_etiket, ymax }}) {{
  const svg = document.getElementById(id); svg.innerHTML = "";
  const W = 560, H = 260, sol = 52, alt = 26;
  const toplam = d => seriler.reduce((a, s) => a + s.deger(d), 0);
  const maks = ymax || Math.max(...veri.map(d => gruplu ? Math.max(...seriler.map(s => s.deger(d))) : toplam(d)));
  const ust = eksen(svg, maks * 1.08, W, H, sol, alt);
  const bant = (W - sol - 6) / veri.length, cg = bant * 0.62;
  const yy = v => (H - alt - 10) * v / ust;
  veri.forEach((d, i) => {{
    const x0 = sol + i * bant + (bant - cg) / 2;
    let taban = H - alt;
    const grup = el("g", {{ class: "cubuk" }}, svg);
    seriler.forEach((s, j) => {{
      const h = yy(s.deger(d));
      const w = gruplu ? cg / seriler.length - 1 : cg;
      const x = gruplu ? x0 + j * (w + 2) : x0;
      const y = gruplu ? H - alt - h : taban - h;
      if (h > 0) el("rect", {{ x, y, width: w, height: Math.max(h - (gruplu ? 0 : 1), 0), rx: Math.min(3, w / 2), fill: s.renk }}, grup);
      if (!gruplu) taban -= h;
    }});
    const t = el("text", {{ x: sol + i * bant + bant / 2, y: H - 8, "text-anchor": "middle" }}, svg); t.textContent = kat(d);
    if (ust_etiket) {{
      const e = el("text", {{ x: sol + i * bant + bant / 2, y: (gruplu ? H - alt - yy(Math.max(...seriler.map(s => s.deger(d)))) : taban) - 4, "text-anchor": "middle" }}, svg);
      e.textContent = ust_etiket(d, i);
    }}
    const hedef = el("rect", {{ x: sol + i * bant, y: 0, width: bant, height: H - alt, fill: "transparent" }}, svg);
    hedef.addEventListener("mousemove", ev => {{ grup.classList.add("etkin"); goster(ev, hover(d)); }});
    hedef.addEventListener("mouseleave", () => {{ grup.classList.remove("etkin"); gizle(); }});
  }});
}}

function g1() {{
  cubukCiz("g1", V.aylar, d => d.kisa,
    [{{ deger: d => d.teorik, renk: "var(--ref)" }}, {{ deger: d => d.uretim, renk: "var(--series-1)" }}],
    {{ gruplu: true, hover: d => `<b>${{d.ay}}</b><br>Teorik: ${{d.f.teorik}} MWh<br>Gerçek: ${{d.f.uretim}} MWh<br>Performans oranı: ${{d.f.po}}<br>Kapasite faktörü: ${{d.f.kf}}` }});
}}
function g2() {{
  const tl = durum.birim === "tl";
  let v = V.aylar.slice();
  const top = d => tl ? d.durus_tl + d.dusuk_tl : d.durus_mwh + d.dusuk_mwh;
  if (durum.sira === "pareto") v.sort((a, b) => top(b) - top(a));
  const genel = v.reduce((a, d) => a + top(d), 0);
  let kum = 0;
  const kumler = v.map(d => (kum += top(d)) / genel);
  cubukCiz("g2", v, d => d.kisa,
    [{{ deger: d => tl ? d.durus_tl : d.durus_mwh, renk: "var(--series-1)" }}, {{ deger: d => tl ? d.dusuk_tl : d.dusuk_mwh, renk: "var(--series-2)" }}],
    {{ hover: d => `<b>${{d.ay}}</b><br>Duruş: ${{d.f.durus_mwh}} MWh · ${{d.f.durus_tl}} TL<br>Düşük performans: ${{d.f.dusuk_mwh}} MWh · ${{d.f.dusuk_tl}} TL<br>Toplam: ${{d.f.kayip_mwh}} MWh · ${{d.f.kayip_tl}} TL<br>Duruş saati: ${{d.f.durus_saat}}`,
       ust_etiket: durum.sira === "pareto" ? (d, i) => (tl ? "%" + Math.round(kumler[i] * 100) : d.kum_mwh) : null }});
}}
function g3() {{
  cubukCiz("g3", V.ruzgar, d => d.etiket.replace(" m/s", ""),
    [{{ deger: d => d.durus, renk: "var(--series-1)" }}, {{ deger: d => d.dusuk, renk: "var(--series-2)" }}],
    {{ hover: d => `<b>${{d.etiket}}</b><br>Kayıp: ${{d.f.kayip}} MWh · ${{d.f.tl}} TL<br>Pay: ${{d.f.pay}} · kümülatif ${{d.f.kum}}<br>Bu aralıkta geçen süre: ${{d.f.saat}} saat`,
       ust_etiket: (d) => d.f.kum.replace(/,\\d$/, "") }});
}}
function g4() {{
  const svg = document.getElementById("g4"); svg.innerHTML = "";
  const W = 260, H = 220, sol = 36, alt = 34, maks = guzelUst(Math.max(...V.senaryolar.map(s => s.alarm)) * 1.1);
  for (let i = 0; i <= 4; i++) {{
    const y = H - alt - (H - alt - 14) * i / 4;
    el("line", {{ x1: sol, x2: W, y1: y, y2: y, stroke: "var(--grid)" }}, svg);
    el("text", {{ x: sol - 5, y: y + 4, "text-anchor": "end" }}, svg).textContent = sayi.format(maks * i / 4);
  }}
  const bant = (W - sol) / V.senaryolar.length, cg = bant * 0.55, yy = v => (H - alt - 14) * v / maks;
  V.senaryolar.forEach((s, i) => {{
    const x = sol + i * bant + (bant - cg) / 2, hs = yy(s.alarm - s.kend), hk = yy(s.kend);
    const g = el("g", {{ class: "cubuk" }}, svg);
    el("rect", {{ x, y: H - alt - hs, width: cg, height: hs, rx: 3, fill: "var(--series-1)" }}, g);
    el("rect", {{ x, y: H - alt - hs - hk, width: cg, height: Math.max(hk - 1, 0), rx: 3, fill: "var(--ref)" }}, g);
    el("text", {{ x: x + cg / 2, y: H - alt - hs - hk - 5, "text-anchor": "middle", "font-weight": s.onerilen ? 700 : 400 }}, svg).textContent = s.f.alarm;
    el("text", {{ x: x + cg / 2, y: H - 18, "text-anchor": "middle", "font-weight": s.onerilen ? 700 : 400 }}, svg).textContent = s.kod + (s.onerilen ? " ★" : "");
    el("text", {{ x: x + cg / 2, y: H - 5, "text-anchor": "middle" }}, svg).textContent = s.ad.match(/\\((.*)\\)/)[1];
    const h = el("rect", {{ x: sol + i * bant, y: 0, width: bant, height: H - alt, fill: "transparent" }}, svg);
    h.addEventListener("mousemove", ev => {{ g.classList.add("etkin"); goster(ev,
      `<b>${{s.kod}} — ${{s.ad}}</b>${{s.onerilen ? " (önerilen)" : ""}}<br>Alarm/yıl: ${{s.f.alarm}} · kendiliğinden düzelen: ${{s.f.kend}} (${{s.f.kend_oran}})<br>Erken yakalanan: ${{s.f.erken}} MWh<br>Önlenebilir (baz): ${{s.f.onl_mwh}} MWh · ${{s.f.onl_tl}} TL<br>Alarm başına: ${{s.f.alarm_basi}} TL`); }});
    h.addEventListener("mouseleave", () => {{ g.classList.remove("etkin"); gizle(); }});
  }});
}}
function duyar() {{
  const x = V.duyarlilik.find(d => d.r === durum.r && d.b === durum.b);
  document.getElementById("onl_tl").textContent = x.f_tl + " TL";
  const baz = durum.r === V.baz.r && durum.b === V.baz.b;
  document.getElementById("onl_mwh").textContent = x.f_mwh + " MWh / yıl" + (baz ? " · baz senaryo" : "");
}}
function secimKur(id, secenekler, etiketler, anahtar, cb) {{
  const k = document.getElementById(id);
  if (!k.children.length) secenekler.forEach((v, i) => {{
    const b = document.createElement("button"); b.textContent = etiketler[i]; b.dataset.v = v; k.appendChild(b);
  }});
  const guncelle = () => [...k.children].forEach(b => b.setAttribute("aria-pressed", String(b.dataset.v) === String(durum[anahtar])));
  k.addEventListener("click", e => {{
    if (e.target.tagName !== "BUTTON") return;
    const v = e.target.dataset.v; durum[anahtar] = isNaN(+v) ? v : +v; guncelle(); cb();
  }});
  guncelle();
}}
function tablo() {{
  document.querySelector("#tablo tbody").innerHTML = V.aylar.map(d =>
    `<tr><td>${{d.ay}}</td><td>${{d.f.teorik}}</td><td>${{d.f.uretim}}</td><td>${{d.f.po}}</td><td>${{d.f.durus_mwh}}</td><td>${{d.f.dusuk_mwh}}</td><td>${{d.f.kayip_tl}}</td><td>${{d.f.durus_saat}}</td></tr>`).join("");
}}
secimKur("birim", ["mwh", "tl"], ["MWh", "TL"], "birim", g2);
secimKur("sira", ["takvim", "pareto"], ["Takvim", "Pareto (büyükten küçüğe)"], "sira", g2);
secimKur("mud", V.mudahale, V.mudahale.map(r => r + " sa"), "r", duyar);
secimKur("bas", V.basari, V.basari_f, "b", duyar);
g1(); g2(); g3(); g4(); duyar(); tablo();
</script>
</body>
</html>
"""
(CIKTI / "dashboard.html").write_text(ek_duzelt(html), encoding="utf-8")
print("Yazıldı:", CIKTI / "dashboard.html")
