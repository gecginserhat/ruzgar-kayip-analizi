"""
Adım 3 — Power BI kiti
Eşikler ve kontrol rakamları outputs/sonuclar.json'dan okunur; elle rakam yazılmaz.
Çıktılar: powerbi/power_query.m, dax_olculer.md, veri_modeli.md, rapor_rehberi.md,
          tema.json, kontrol_listesi.md
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ortak import KOK, SONUC_JSON, ek_duzelt, RENK, tr, yuzde, json_oku  # noqa: E402

S = json_oku(SONUC_JSON)
E, K, P = S["esikler"], S["kpi"], S["parametreler"]
ON = S["onerilen"]
PBI = KOK / "powerbi"
PBI.mkdir(exist_ok=True)

NOMINAL = int(E["nominal_kw"])
CUTIN = E["cutin_gozlenen_ms"]
SIFIR = E["sifir_uretim_esigi_kw"]
PTF_DOSYA = S["kalite"]["ptf_dosya"]

# ----------------------------------------------------------------------------
# power_query.m
# ----------------------------------------------------------------------------
m_kodu = f"""// =====================================================================
// Rüzgar Türbini Kayıp Analizi — Power Query (M)
// Her sorgu Power BI'da AYRI bir sorgu olarak oluşturulur:
//   Giriş > Veri Al > Boş Sorgu > Gelişmiş Düzenleyici > ilgili bloğu yapıştır.
// Eşikler src/01_hazirlik.py tarafından veriden çıkarıldı (bkz. data/processed/esikler.json).
// =====================================================================


// ---------------------------------------------------------------------
// SORGU 1: VeriKlasoru  (Parametre — kendi klasör yolunuzla değiştirin, sonda \\ olsun)
// ---------------------------------------------------------------------
"C:\\ruzgar-kayip-analizi\\data\\" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]


// ---------------------------------------------------------------------
// SORGU 2: Esikler  (Kayıt — veriden çıkarılan parametreler)
// ---------------------------------------------------------------------
[
    NominalKW      = {NOMINAL},     // verideki en yüksek üretim {tr(E['maks_uretim_kw'], 1)} kW → 100 kW'a yuvarlandı
    CutInMs        = {CUTIN},      // gözlenen cut-in (m/s)
    SifirEsikKW    = {SIFIR},      // "yaklaşık sıfır" üretim eşiği (kW)
    PtfDosyaAdi    = "{PTF_DOSYA}"
]


// ---------------------------------------------------------------------
// SORGU 3: PTF  (EPİAŞ saatlik piyasa takas fiyatı)
// ---------------------------------------------------------------------
let
    Kaynak      = Excel.Workbook(File.Contents(VeriKlasoru & Esikler[PtfDosyaAdi]), null, true),
    Sayfa       = Kaynak{{[Kind = "Sheet"]}}[Data],
    Basliklar   = Table.PromoteHeaders(Sayfa, [PromoteAllScalars = true]),
    // EPİAŞ dışa aktarımlarında sütun adları değişebilir: ilk 3 sütun Tarih, Saat, PTF (TL/MWh) kabul edilir
    Adlar       = List.FirstN(Table.ColumnNames(Basliklar), 3),
    Yeniden     = Table.RenameColumns(Table.SelectColumns(Basliklar, Adlar),
                    List.Zip({{Adlar, {{"TarihHam", "SaatHam", "PtfHam"}}}})),
    TarihTipli  = Table.AddColumn(Yeniden, "Tarih", each
                    if Value.Is([TarihHam], type datetime) then Date.From([TarihHam])
                    else if Value.Is([TarihHam], type date) then [TarihHam]
                    else Date.FromText(Text.Start(Text.Trim(Text.From([TarihHam])), 10), [Format = "dd.MM.yyyy", Culture = "tr-TR"]),
                    type date),
    SaatNo      = Table.AddColumn(TarihTipli, "SaatNo", each
                    if Value.Is([SaatHam], type time) then Time.Hour([SaatHam])
                    else if Value.Is([SaatHam], type datetime) then Time.Hour(DateTime.Time([SaatHam]))
                    else Number.From(Text.BeforeDelimiter(Text.Trim(Text.From([SaatHam])), ":")),
                    Int64.Type),
    Anahtar     = Table.AddColumn(SaatNo, "SaatAnahtari", each
                    DateTime.From([Tarih]) + #duration(0, [SaatNo], 0, 0), type datetime),
    Fiyat       = Table.AddColumn(Anahtar, "PTF_TL_MWh", each
                    if Value.Is([PtfHam], type number) then [PtfHam]
                    else Number.From(Text.From([PtfHam]), "tr-TR"), type number),
    Sonuc       = Table.SelectColumns(Fiyat, {{"Tarih", "SaatNo", "SaatAnahtari", "PTF_TL_MWh"}}),
    Yil2018     = Table.SelectRows(Sonuc, each Date.Year([Tarih]) = 2018),
    Tekil       = Table.Distinct(Yil2018, {{"SaatAnahtari"}})
in
    Tekil


// ---------------------------------------------------------------------
// SORGU 4: Scada  (10 dakikalık SCADA + PTF + türetilmiş kayıp sütunları)
// ---------------------------------------------------------------------
let
    Kaynak      = Csv.Document(File.Contents(VeriKlasoru & "T1.csv"),
                    [Delimiter = ",", Columns = 5, Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Basliklar   = Table.PromoteHeaders(Kaynak, [PromoteAllScalars = true]),
    // BOM veya farklı başlık yazımlarına karşı sütunları sırayla yeniden adlandır
    Yeniden     = Table.RenameColumns(Basliklar, List.Zip({{Table.ColumnNames(Basliklar),
                    {{"ZamanMetin", "UretimKwHam", "RuzgarHiziMs", "TeorikKw", "RuzgarYonu"}}}})),
    Tipler      = Table.TransformColumnTypes(Yeniden, {{
                    {{"UretimKwHam", type number}}, {{"RuzgarHiziMs", type number}},
                    {{"TeorikKw", type number}}, {{"RuzgarYonu", type number}}}}, "en-US"),
    // "01 01 2018 00:00" → gün ay yıl saat:dakika
    Zaman       = Table.AddColumn(Tipler, "Zaman", each
                    let p = Text.Split([ZamanMetin], " "), s = Text.Split(p{{3}}, ":")
                    in #datetime(Number.From(p{{2}}), Number.From(p{{1}}), Number.From(p{{0}}),
                                 Number.From(s{{0}}), Number.From(s{{1}}), 0), type datetime),
    Tarih       = Table.AddColumn(Zaman, "Tarih", each Date.From([Zaman]), type date),
    Anahtar     = Table.AddColumn(Tarih, "SaatAnahtari", each
                    [Zaman] - #duration(0, 0, Time.Minute(DateTime.Time([Zaman])), 0), type datetime),
    // Negatif üretim = iç tüketim → üretim hesabında 0
    Uretim      = Table.AddColumn(Anahtar, "UretimKw", each List.Max({{[UretimKwHam], 0}}), type number),
    // 10 dk kW → MWh: 6'ya böl (kWh), 1000'e böl (MWh)
    UretimMWh   = Table.AddColumn(Uretim, "UretimMWh", each [UretimKw] / 6 / 1000, type number),
    TeorikMWh   = Table.AddColumn(UretimMWh, "TeorikMWh", each [TeorikKw] / 6 / 1000, type number),
    KayipMWh    = Table.AddColumn(TeorikMWh, "KayipMWh", each List.Max({{[TeorikKw] - [UretimKw], 0}}) / 6 / 1000, type number),
    FazlaMWh    = Table.AddColumn(KayipMWh, "FazlaUretimMWh", each List.Max({{[UretimKw] - [TeorikKw], 0}}) / 6 / 1000, type number),
    Durus       = Table.AddColumn(FazlaMWh, "DurusMu", each
                    [RuzgarHiziMs] >= Esikler[CutInMs] and [UretimKwHam] <= Esikler[SifirEsikKW], type logical),
    KayipTuru   = Table.AddColumn(Durus, "KayipTuru", each
                    if [DurusMu] then "Duruş" else if [KayipMWh] > 0 then "Düşük performans" else "Kayıp yok", type text),
    Durum       = Table.AddColumn(KayipTuru, "Durum", each
                    if [DurusMu] then "Duruş"
                    else if [TeorikKw] <= 0 then "Rüzgar yetersiz"
                    else if [RuzgarHiziMs] < Esikler[CutInMs] then "Devreye giriş bölgesi"
                    else "Çalışıyor", type text),
    AralikSira  = Table.AddColumn(Durum, "RuzgarAraligiSira", each
                    let v = [RuzgarHiziMs],
                        kenar = {{0, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 20, 30}},
                        i = List.Count(List.Select(kenar, each _ <= v)) - 1
                    in i, Int64.Type),
    Aralik      = Table.AddColumn(AralikSira, "RuzgarAraligi", each
                    let kenar = {{0, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 20, 30}}
                    in Text.From(kenar{{[RuzgarAraligiSira]}}) & "-" & Text.From(kenar{{[RuzgarAraligiSira] + 1}}) & " m/s", type text),
    Birlesik    = Table.NestedJoin(Aralik, {{"SaatAnahtari"}}, PTF, {{"SaatAnahtari"}}, "P", JoinKind.LeftOuter),
    Acilmis     = Table.ExpandTableColumn(Birlesik, "P", {{"PTF_TL_MWh"}}),
    KayipTL     = Table.AddColumn(Acilmis, "KayipTL", each [KayipMWh] * [PTF_TL_MWh], type number),
    UretimTL    = Table.AddColumn(KayipTL, "UretimTL", each [UretimMWh] * [PTF_TL_MWh], type number),
    Sonuc       = Table.RemoveColumns(UretimTL, {{"ZamanMetin", "DurusMu"}})
in
    Sonuc


// ---------------------------------------------------------------------
// SORGU 5: Alarm  (Python'un ürettiği önerilen senaryo ({S['onerilen_senaryo']}) alarm olayları)
//   Dosya: outputs/alarm_olaylari.csv — VeriKlasoru'nun bir üst klasöründeki outputs\\
// ---------------------------------------------------------------------
let
    Yol         = Text.BeforeDelimiter(VeriKlasoru, "data\\", {{0, RelativePosition.FromEnd}}) & "outputs\\alarm_olaylari.csv",
    Kaynak      = Csv.Document(File.Contents(Yol), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Basliklar   = Table.PromoteHeaders(Kaynak, [PromoteAllScalars = true]),
    Tipler      = Table.TransformColumnTypes(Basliklar, {{
                    {{"baslangic", type datetime}}, {{"bitis", type datetime}}, {{"alarm_zamani", type datetime}},
                    {{"kayit", Int64.Type}}, {{"sure_saat", type number}},
                    {{"kayip_mwh", type number}}, {{"kayip_tl", type number}},
                    {{"alarm_sonrasi_kayip_mwh", type number}}, {{"alarm_sonrasi_kayip_tl", type number}},
                    {{"onlenebilir_mwh_baz", type number}}, {{"onlenebilir_tl_baz", type number}},
                    {{"kendiliginden_duzelen", type logical}}}}, "en-US"),
    AlarmTarihi = Table.AddColumn(Tipler, "AlarmTarihi", each Date.From([alarm_zamani]), type date)
in
    AlarmTarihi
"""
(PBI / "power_query.m").write_text(m_kodu, encoding="utf-8")

# ----------------------------------------------------------------------------
# dax_olculer.md
# ----------------------------------------------------------------------------
dax = f"""# DAX Ölçüleri

Tüm ölçüleri **_Ölçüler** adlı boş bir tabloda toplayın (Giriş > Veri Gir > boş tablo, adı `_Ölçüler`).
Görüntüleme biçimleri tabloda verilmiştir. Eşik değerleri veriden çıkarılmıştır
(nominal güç {tr(NOMINAL)} kW, gözlenen cut-in {tr(CUTIN, 1)} m/s).

## 1. Temel üretim ölçüleri

| Ölçü | Biçim | Açıklama |
|---|---|---|
| Üretim MWh | `#,0.0` | Gerçekleşen üretim. Negatif değerler 0'a çekilmiş `UretimMWh` toplamı. |
| Teorik MWh | `#,0.0` | Üretici güç eğrisine göre o rüzgarda üretilmesi gereken enerji. |
| Net Açık MWh | `#,0.0` | Teorik − gerçekleşen. Teorik üstü üretimle mahsuplaşmış fark. |
| Performans Oranı | `0.0%` | Gerçekleşen / teorik. 1'e ne kadar yakınsa türbin eğriye o kadar sadık. |
| Kapasite Faktörü | `0.0%` | Üretim / (nominal MW × veri olan saat). Türbinin ne kadar "dolu" çalıştığı. |
| Veri Saati | `#,0.0` | Kayıt sayısı / 6. Eksik SCADA aralıkları dışarıda kalır. |

```dax
Üretim MWh = SUM ( Scada[UretimMWh] )

Teorik MWh = SUM ( Scada[TeorikMWh] )

Net Açık MWh = [Teorik MWh] - [Üretim MWh]

Performans Oranı = DIVIDE ( [Üretim MWh], [Teorik MWh] )

Nominal MW = {NOMINAL / 1000}

Veri Saati = DIVIDE ( COUNTROWS ( Scada ), 6 )

Kapasite Faktörü = DIVIDE ( [Üretim MWh], [Nominal MW] * [Veri Saati] )
```

## 2. Kayıp ölçüleri

| Ölçü | Biçim | Açıklama |
|---|---|---|
| Kayıp MWh | `#,0.0` | Brüt kayıp: her 10 dakikada teorik − gerçekleşen farkının pozitif kısmı. |
| Teorik Üstü Üretim MWh | `#,0.0` | Gerçekleşenin teoriği aştığı kayıtlardaki fazla (kayıptan mahsup edilmez). |
| Duruş Kaybı MWh | `#,0.0` | Duruş kayıtlarındaki kayıp (rüzgar ≥ cut-in, üretim ≈ 0). |
| Düşük Performans Kaybı MWh | `#,0.0` | Türbin çalışırken eğrinin altında kalmasından doğan kayıp. |
| Kayıp TL | `#,0 "TL"` | Her 10 dakikalık kayıp × o saatin PTF'si. |
| Duruş Kaybı TL / Düşük Performans Kaybı TL | `#,0 "TL"` | Kayıp TL'nin türlere ayrımı. |
| Kayıp Birim Değeri | `#,0.00` | Kayıp TL / Kayıp MWh (TL/MWh). Kaybın hangi fiyat saatlerinde yaşandığını gösterir. |
| Duruş Payı | `0.0%` | Duruş kaybının brüt kayıp içindeki payı. |

```dax
Kayıp MWh = SUM ( Scada[KayipMWh] )

Teorik Üstü Üretim MWh = SUM ( Scada[FazlaUretimMWh] )

Duruş Kaybı MWh = CALCULATE ( [Kayıp MWh], Scada[KayipTuru] = "Duruş" )

Düşük Performans Kaybı MWh = CALCULATE ( [Kayıp MWh], Scada[KayipTuru] = "Düşük performans" )

Kayıp TL = SUM ( Scada[KayipTL] )

Duruş Kaybı TL = CALCULATE ( [Kayıp TL], Scada[KayipTuru] = "Duruş" )

Düşük Performans Kaybı TL = CALCULATE ( [Kayıp TL], Scada[KayipTuru] = "Düşük performans" )

Kayıp Birim Değeri = DIVIDE ( [Kayıp TL], [Kayıp MWh] )

Duruş Payı = DIVIDE ( [Duruş Kaybı MWh], [Kayıp MWh] )
```

## 3. Duruş ve kullanılabilirlik

| Ölçü | Biçim | Açıklama |
|---|---|---|
| Duruş Saati | `#,0.0` | Duruş olarak işaretlenen kayıt sayısı / 6. |
| Rüzgarlı Saat | `#,0.0` | Rüzgarın cut-in hızına eşit/üstünde olduğu saat. |
| Kullanılabilirlik | `0.0%` | 1 − Duruş Saati / Rüzgarlı Saat (zamana dayalı). |

```dax
Duruş Saati = DIVIDE ( CALCULATE ( COUNTROWS ( Scada ), Scada[Durum] = "Duruş" ), 6 )

Rüzgarlı Saat = DIVIDE ( CALCULATE ( COUNTROWS ( Scada ), Scada[RuzgarHiziMs] >= {CUTIN} ), 6 )

Kullanılabilirlik = 1 - DIVIDE ( [Duruş Saati], [Rüzgarlı Saat] )
```

## 4. Pareto (kümülatif pay)

Aylara göre Pareto için (eksen: `Tarih[AyAdi]`):

```dax
Kümülatif Kayıp Payı (Ay) =
VAR Mevcut = [Kayıp MWh]
VAR Aylar = ADDCOLUMNS ( ALLSELECTED ( Tarih[AyAdi] ), "@k", [Kayıp MWh] )
VAR Kumulatif = SUMX ( FILTER ( Aylar, [@k] >= Mevcut ), [@k] )
RETURN DIVIDE ( Kumulatif, SUMX ( Aylar, [@k] ) )
```

Rüzgar aralığına göre Pareto için (eksen: `Scada[RuzgarAraligi]`):

```dax
Kümülatif Kayıp Payı (Rüzgar) =
VAR Mevcut = [Kayıp MWh]
VAR Araliklar = ADDCOLUMNS ( ALLSELECTED ( Scada[RuzgarAraligi] ), "@k", [Kayıp MWh] )
VAR Kumulatif = SUMX ( FILTER ( Araliklar, [@k] >= Mevcut ), [@k] )
RETURN DIVIDE ( Kumulatif, SUMX ( Araliklar, [@k] ) )
```

## 5. Alarm (önerilen senaryo: {S['onerilen_senaryo']} — {ON['ad']})

| Ölçü | Biçim | Açıklama |
|---|---|---|
| Alarm Sayısı | `#,0` | 1 saat boyunca üretim < teorik × %{tr(ON['esik'] * 100)} koşulunun ürettiği alarm. |
| Kendiliğinden Düzelen Alarm | `#,0` | Alarmdan sonraki 1 saat içinde biten olay (gereksiz alarm adayı). |
| Erken Yakalanan Kayıp MWh | `#,0.0` | Alarm anından sonra olay bitene kadar yaşanan kayıp. |
| Önlenebilir Kayıp TL (Baz) | `#,0 "TL"` | {P['baz_mudahale_saat']} saat müdahale süresi ve %{tr(P['baz_basari'] * 100)} giderme başarısıyla önlenebilir kayıp. |

```dax
Alarm Sayısı = COUNTROWS ( Alarm )

Kendiliğinden Düzelen Alarm = CALCULATE ( COUNTROWS ( Alarm ), Alarm[kendiliginden_duzelen] = TRUE () )

Erken Yakalanan Kayıp MWh = SUM ( Alarm[alarm_sonrasi_kayip_mwh] )

Önlenebilir Kayıp MWh (Baz) = SUM ( Alarm[onlenebilir_mwh_baz] )

Önlenebilir Kayıp TL (Baz) = SUM ( Alarm[onlenebilir_tl_baz] )

Önlenebilir Pay = DIVIDE ( [Önlenebilir Kayıp MWh (Baz)], CALCULATE ( [Kayıp MWh], ALL ( Scada ) ) )
```

## 6. Fiyat

```dax
Ortalama PTF = AVERAGE ( PTF[PTF_TL_MWh] )
```
"""
(PBI / "dax_olculer.md").write_text(ek_duzelt(dax), encoding="utf-8")

# ----------------------------------------------------------------------------
# veri_modeli.md
# ----------------------------------------------------------------------------
model = f"""# Veri Modeli

Yıldız şemaya yakın, sade bir model: bir tarih boyutu, bir ana olgu tablosu (Scada),
iki yardımcı olgu tablosu (PTF, Alarm).

```mermaid
erDiagram
    Tarih ||--o{{ Scada : "Date → Tarih"
    Tarih ||--o{{ PTF : "Date → Tarih"
    Tarih ||--o{{ Alarm : "Date → AlarmTarihi"
    Tarih {{
        date Date PK
        int Yil
        int AyNo
        string AyAdi
        string AyKisa
        int Ceyrek
    }}
    Scada {{
        datetime Zaman
        date Tarih FK
        datetime SaatAnahtari
        number RuzgarHiziMs
        number UretimKw
        number TeorikKw
        number UretimMWh
        number TeorikMWh
        number KayipMWh
        number KayipTL
        number PTF_TL_MWh
        string Durum
        string KayipTuru
        string RuzgarAraligi
    }}
    PTF {{
        date Tarih FK
        datetime SaatAnahtari
        number PTF_TL_MWh
    }}
    Alarm {{
        datetime alarm_zamani
        date AlarmTarihi FK
        number sure_saat
        number alarm_sonrasi_kayip_mwh
        number onlenebilir_tl_baz
        bool kendiliginden_duzelen
    }}
```

## Tablolar

| Tablo | Tür | Satır (2018) | Tanecik | Kaynak |
|---|---|---|---|---|
| Scada | Olgu | {tr(K['kayit'])} | 10 dakika | `T1.csv` + PTF birleştirmesi (Power Query) |
| PTF | Olgu | {tr(S['kalite']['ptf_saat'])} | 1 saat | `{PTF_DOSYA}` |
| Alarm | Olgu | {tr(ON['alarm'])} | Alarm olayı | `outputs/alarm_olaylari.csv` (Python) |
| Tarih | Boyut | 365 | Gün | DAX hesaplanmış tablo |

PTF fiyatı Scada tablosuna Power Query'de `SaatAnahtari` üzerinden zaten eklenir; PTF tablosu
yalnızca saatlik fiyat analizi (ortalama PTF, fiyat profili) için ayrıca yüklenir.

## İlişkiler

| Kimden (1) | Kime (*) | Çapraz filtre | Etkin |
|---|---|---|---|
| `Tarih[Date]` | `Scada[Tarih]` | Tek yön | Evet |
| `Tarih[Date]` | `PTF[Tarih]` | Tek yön | Evet |
| `Tarih[Date]` | `Alarm[AlarmTarihi]` | Tek yön | Evet |

Scada ile PTF arasında doğrudan ilişki **kurulmaz** (fiyat zaten Scada'da). Çok-çok ilişki yoktur.

## Tarih tablosu (DAX)

Modelleme > Yeni Tablo:

```dax
Tarih =
ADDCOLUMNS (
    CALENDAR ( DATE ( 2018, 1, 1 ), DATE ( 2018, 12, 31 ) ),
    "Yil", YEAR ( [Date] ),
    "AyNo", MONTH ( [Date] ),
    "AyAdi", SWITCH ( MONTH ( [Date] ),
        1, "Ocak", 2, "Şubat", 3, "Mart", 4, "Nisan", 5, "Mayıs", 6, "Haziran",
        7, "Temmuz", 8, "Ağustos", 9, "Eylül", 10, "Ekim", 11, "Kasım", 12, "Aralık" ),
    "AyKisa", SWITCH ( MONTH ( [Date] ),
        1, "Oca", 2, "Şub", 3, "Mar", 4, "Nis", 5, "May", 6, "Haz",
        7, "Tem", 8, "Ağu", 9, "Eyl", 10, "Eki", 11, "Kas", 12, "Ara" ),
    "Ceyrek", "Ç" & QUARTER ( [Date] )
)
```

Ardından:
1. Tabloyu seçin > **Tablo araçları > Tarih tablosu olarak işaretle** > `Date`.
2. `AyAdi` ve `AyKisa` sütunlarını seçin > **Sütuna göre sırala** > `AyNo`.
3. `Scada[RuzgarAraligi]` sütununu seçin > **Sütuna göre sırala** > `RuzgarAraligiSira`.
4. `Scada` içindeki ham sütunları (`UretimKwHam`, `RuzgarYonu`, `SaatAnahtari`) rapor görünümünde gizleyin.
"""
(PBI / "veri_modeli.md").write_text(ek_duzelt(model), encoding="utf-8")

# ----------------------------------------------------------------------------
# rapor_rehberi.md
# ----------------------------------------------------------------------------
rehber = f"""# Rapor Rehberi — 3 Sayfa

Ön koşullar: `power_query.m` içindeki 5 sorgu yüklendi, `veri_modeli.md`'deki Tarih tablosu ve
ilişkiler kuruldu, `dax_olculer.md`'deki ölçüler eklendi, **Görünüm > Temalar > Temaya gözat**
ile `tema.json` yüklendi. Sayfa boyutu: 16:9 (1280 × 720).

Her sayfanın üstünde aynı **filtre şeridi** olsun (sol üst, tek satır):
- Dilimleyici 1: `Tarih[AyAdi]` — Stil: Açılır liste, çoklu seçim açık, "Tümünü seç" açık
- Dilimleyici 2: `Scada[KayipTuru]` — Stil: Kutucuk (Duruş / Düşük performans)
- Görünüm > **Dilimleyicileri eşitle**: iki dilimleyiciyi üç sayfada da eşitleyin.

---

## Sayfa 1 — Genel Bakış
**Tek mesaj:** "Türbin teorik üretimin {yuzde(K['net_acik_oran'])} altında kaldı; brüt kayıp {tr(K['kayip_mwh'])} MWh = {tr(K['kayip_tl'])} TL."

| # | Görsel | Alanlar | Ayarlar |
|---|---|---|---|
| 1 | Kart (yeni kart görseli, 5 kart yan yana) | `Üretim MWh`, `Teorik MWh`, `Performans Oranı`, `Kayıp MWh`, `Kayıp TL` | Başlık: ölçü adı; ondalık: MWh 0, oran 1 |
| 2 | Kart (2 kart) | `Kapasite Faktörü`, `Kullanılabilirlik` | Daha küçük boyut, 2. satır |
| 3 | Kümelenmiş sütun grafiği | X: `Tarih[AyKisa]`; Y: `Teorik MWh`, `Üretim MWh` | Teorik açık gri, Üretim mavi; veri etiketleri kapalı |
| 4 | Çizgi grafiği | X: `Tarih[AyKisa]`; Y: `Performans Oranı` | Y ekseni %60–%100; işaretçiler açık; sabit çizgi: yıllık ortalama ({yuzde(K['performans_orani'])}) |
| 5 | Metin kutusu | — | Sayfa mesajı (yukarıdaki cümle) |

Filtre: sayfa düzeyinde yok (dilimleyiciler yeterli).

---

## Sayfa 2 — Kayıp Analizi
**Tek mesaj:** "Kaybın {yuzde(S['pareto_ozet']['ay_ilk3_pay'], 0)}'ü üç ayda ({", ".join(S['pareto_ozet']['ay_ilk3'])}); %80'i için {S['pareto_ozet']['ay_80_icin_n']} ay gerekiyor."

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
**Tek mesaj:** "{tr(K['durus_saat'])} saat duruş, {tr(K['durus_kaybi_mwh'])} MWh. En büyük 5 duruş olayı duruş kaybının {yuzde(S['durus_olaylari']['en_buyuk5_pay'], 0)}'i."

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
"""
(PBI / "rapor_rehberi.md").write_text(ek_duzelt(rehber), encoding="utf-8")

# ----------------------------------------------------------------------------
# tema.json
# ----------------------------------------------------------------------------
tema = {
    "name": "Rüzgar Kayıp — Sade",
    "dataColors": [RENK["seri1"], RENK["seri2"], RENK["seri3"], "#f2a600", "#ee7fac",
                   "#008a17", "#6a4ce2", "#ec4647"],
    "background": "#FFFFFF",
    "foreground": RENK["metin"],
    "tableAccent": RENK["seri1"],
    "good": "#0aac23", "neutral": "#fbb315", "bad": "#dc3c3d",
    "maximum": "#0e3d7e", "center": "#6aabf1", "minimum": "#cce3fd",
    "textClasses": {
        "callout": {"fontSize": 26, "fontFace": "Segoe UI Semibold", "color": RENK["metin"]},
        "title": {"fontSize": 12, "fontFace": "Segoe UI Semibold", "color": RENK["metin"]},
        "header": {"fontSize": 11, "fontFace": "Segoe UI Semibold", "color": RENK["metin"]},
        "label": {"fontSize": 10, "fontFace": "Segoe UI", "color": RENK["metin2"]},
    },
    "visualStyles": {
        "*": {"*": {
            "background": [{"show": True, "color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}],
            "border": [{"show": False}],
            "dropShadow": [{"show": False}],
            "title": [{"show": True, "fontColor": {"solid": {"color": RENK["metin"]}}, "fontSize": 12}],
            "categoryAxis": [{"gridlineShow": False, "labelColor": {"solid": {"color": RENK["metin2"]}}}],
            "valueAxis": [{"gridlineShow": True, "gridlineColor": {"solid": {"color": RENK["izgara"]}},
                           "labelColor": {"solid": {"color": RENK["metin2"]}}}],
        }},
        "page": {"*": {"background": [{"color": {"solid": {"color": "#F7F7F7"}}, "transparency": 0}]}},
    },
}
(PBI / "tema.json").write_text(json.dumps(tema, ensure_ascii=False, indent=2), encoding="utf-8")

# ----------------------------------------------------------------------------
# kontrol_listesi.md
# ----------------------------------------------------------------------------
satir = lambda ad, deger, kaynak: f"| ☐ | {ad} | **{deger}** | {kaynak} |"  # noqa: E731
kontroller = [
    satir("Üretim MWh", tr(K["uretim_mwh"], 1), "Sayfa 1 kart"),
    satir("Teorik MWh", tr(K["teorik_mwh"], 1), "Sayfa 1 kart"),
    satir("Net Açık MWh", tr(K["net_acik_mwh"], 1), "Ölçü (kart eklenirse)"),
    satir("Performans Oranı", yuzde(K["performans_orani"]), "Sayfa 1 kart"),
    satir("Kapasite Faktörü", yuzde(K["kapasite_faktoru"]), "Sayfa 1 kart"),
    satir("Kullanılabilirlik", yuzde(K["kullanilabilirlik"]), "Sayfa 1 kart"),
    satir("Kayıp MWh", tr(K["kayip_mwh"], 1), "Sayfa 1 kart"),
    satir("Kayıp TL", tr(K["kayip_tl"]), "Sayfa 1 kart"),
    satir("Duruş Kaybı MWh", tr(K["durus_kaybi_mwh"], 1), "Sayfa 2 kart"),
    satir("Düşük Performans Kaybı MWh", tr(K["dusuk_perf_kaybi_mwh"], 1), "Sayfa 2 kart"),
    satir("Duruş Kaybı TL", tr(K["durus_kaybi_tl"]), "Ölçü"),
    satir("Düşük Performans Kaybı TL", tr(K["dusuk_perf_kaybi_tl"]), "Ölçü"),
    satir("Kayıp Birim Değeri (TL/MWh)", tr(K["kayip_birim_deger"], 2), "Sayfa 2 kart"),
    satir("Teorik Üstü Üretim MWh", tr(K["fazla_uretim_mwh"], 1), "Ölçü"),
    satir("Duruş Saati", tr(K["durus_saat"], 1), "Sayfa 3 kart"),
    satir("Rüzgarlı Saat", tr(K["ruzgarli_saat"], 1), "Ölçü"),
    satir("Veri Saati", tr(K["saat_veri"], 1), "Ölçü"),
    satir("Alarm Sayısı", tr(ON["alarm"]), "Sayfa 3 kart"),
    satir("Kendiliğinden Düzelen Alarm", tr(ON["kendiliginden_duzelen"]), "Sayfa 3 kart"),
    satir("Erken Yakalanan Kayıp MWh", tr(ON["erken_yakalanan_mwh"], 1), "Ölçü"),
    satir("Önlenebilir Kayıp TL (Baz)", tr(ON["onlenebilir_tl"]), "Sayfa 3 kart"),
    satir("Ortalama PTF (TL/MWh)", tr(K["ptf_ort"], 2), "Ölçü"),
]
aylik = "\n".join(
    f"| {a['ay']} | {tr(a['uretim_mwh'], 1)} | {tr(a['teorik_mwh'], 1)} | {yuzde(a['performans_orani'])} | "
    f"{tr(a['kayip_mwh'], 1)} | {tr(a['kayip_tl'])} | {tr(a['durus_saat'], 1)} |" for a in S["aylik"])
kontrol = f"""# Power BI Kontrol Listesi

Bu rakamlar `src/02_analiz.py` çıktısından (`outputs/sonuclar.json`) otomatik üretilmiştir.
Tüm dilimleyiciler temizken Power BI kartları bu değerleri göstermelidir.
Power BI'ın yuvarlaması nedeniyle son basamakta ±1 fark kabul edilebilir; daha büyük fark varsa
Power Query adımlarını ve eşikleri (`Esikler` sorgusu) kontrol edin.

## Yıllık kartlar

| ✓ | Ölçü | Beklenen | Nerede |
|---|---|---|---|
{chr(10).join(kontroller)}

## Aylık tablo (Sayfa 1 ve 2)

| Ay | Üretim MWh | Teorik MWh | Performans Oranı | Kayıp MWh | Kayıp TL | Duruş Saati |
|---|---|---|---|---|---|---|
{aylik}

## Satır sayıları (Power Query sonrası)

| ✓ | Tablo | Beklenen satır |
|---|---|---|
| ☐ | Scada | {tr(K['kayit'])} |
| ☐ | PTF | {tr(S['kalite']['ptf_saat'])} |
| ☐ | Alarm | {tr(ON['alarm'])} |
| ☐ | Scada'da PTF'si boş satır | {tr(S['kalite']['ptf_eslesmeyen_kayit'])} |

## Sık hatalar
- **Üretim MWh beklenenden yüksekse:** `UretimKw` yerine `UretimKwHam` toplanıyor olabilir (negatifler 0'a çekilmemiş).
- **Duruş Saati farklıysa:** `Esikler[CutInMs]` = {tr(CUTIN, 1)} ve `Esikler[SifirEsikKW]` = {tr(SIFIR)} olmalı; karşılaştırma `>=` ve `<=`.
- **Kayıp TL boş veya düşükse:** PTF birleştirmesinde `SaatAnahtari` dakikası sıfırlanmamış olabilir.
- **Aylar alfabetik sıralıysa:** `AyAdi` → Sütuna göre sırala → `AyNo`.
"""
(PBI / "kontrol_listesi.md").write_text(ek_duzelt(kontrol), encoding="utf-8")
print("Power BI kiti yazıldı:", sorted(p.name for p in PBI.iterdir()))
