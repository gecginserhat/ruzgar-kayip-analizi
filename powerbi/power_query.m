// =====================================================================
// Rüzgar Türbini Kayıp Analizi — Power Query (M)
// Her sorgu Power BI'da AYRI bir sorgu olarak oluşturulur:
//   Giriş > Veri Al > Boş Sorgu > Gelişmiş Düzenleyici > ilgili bloğu yapıştır.
// Eşikler src/01_hazirlik.py tarafından veriden çıkarıldı (bkz. data/processed/esikler.json).
// =====================================================================


// ---------------------------------------------------------------------
// SORGU 1: VeriKlasoru  (Parametre — kendi klasör yolunuzla değiştirin, sonda \ olsun)
// ---------------------------------------------------------------------
"C:\ruzgar-kayip-analizi\data\" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]


// ---------------------------------------------------------------------
// SORGU 2: Esikler  (Kayıt — veriden çıkarılan parametreler)
// ---------------------------------------------------------------------
[
    NominalKW      = 3600,     // verideki en yüksek üretim 3.618,7 kW → 100 kW'a yuvarlandı
    CutInMs        = 3.4,      // gözlenen cut-in (m/s)
    SifirEsikKW    = 1.0,      // "yaklaşık sıfır" üretim eşiği (kW)
    PtfDosyaAdi    = "PTF-01012018-31122018.xlsx"
]


// ---------------------------------------------------------------------
// SORGU 3: PTF  (EPİAŞ saatlik piyasa takas fiyatı)
// ---------------------------------------------------------------------
let
    Kaynak      = Excel.Workbook(File.Contents(VeriKlasoru & Esikler[PtfDosyaAdi]), null, true),
    Sayfa       = Kaynak{[Kind = "Sheet"]}[Data],
    Basliklar   = Table.PromoteHeaders(Sayfa, [PromoteAllScalars = true]),
    // EPİAŞ dışa aktarımlarında sütun adları değişebilir: ilk 3 sütun Tarih, Saat, PTF (TL/MWh) kabul edilir
    Adlar       = List.FirstN(Table.ColumnNames(Basliklar), 3),
    Yeniden     = Table.RenameColumns(Table.SelectColumns(Basliklar, Adlar),
                    List.Zip({Adlar, {"TarihHam", "SaatHam", "PtfHam"}})),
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
    Sonuc       = Table.SelectColumns(Fiyat, {"Tarih", "SaatNo", "SaatAnahtari", "PTF_TL_MWh"}),
    Yil2018     = Table.SelectRows(Sonuc, each Date.Year([Tarih]) = 2018),
    Tekil       = Table.Distinct(Yil2018, {"SaatAnahtari"})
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
    Yeniden     = Table.RenameColumns(Basliklar, List.Zip({Table.ColumnNames(Basliklar),
                    {"ZamanMetin", "UretimKwHam", "RuzgarHiziMs", "TeorikKw", "RuzgarYonu"}})),
    Tipler      = Table.TransformColumnTypes(Yeniden, {
                    {"UretimKwHam", type number}, {"RuzgarHiziMs", type number},
                    {"TeorikKw", type number}, {"RuzgarYonu", type number}}, "en-US"),
    // "01 01 2018 00:00" → gün ay yıl saat:dakika
    Zaman       = Table.AddColumn(Tipler, "Zaman", each
                    let p = Text.Split([ZamanMetin], " "), s = Text.Split(p{3}, ":")
                    in #datetime(Number.From(p{2}), Number.From(p{1}), Number.From(p{0}),
                                 Number.From(s{0}), Number.From(s{1}), 0), type datetime),
    Tarih       = Table.AddColumn(Zaman, "Tarih", each Date.From([Zaman]), type date),
    Anahtar     = Table.AddColumn(Tarih, "SaatAnahtari", each
                    [Zaman] - #duration(0, 0, Time.Minute(DateTime.Time([Zaman])), 0), type datetime),
    // Negatif üretim = iç tüketim → üretim hesabında 0
    Uretim      = Table.AddColumn(Anahtar, "UretimKw", each List.Max({[UretimKwHam], 0}), type number),
    // 10 dk kW → MWh: 6'ya böl (kWh), 1000'e böl (MWh)
    UretimMWh   = Table.AddColumn(Uretim, "UretimMWh", each [UretimKw] / 6 / 1000, type number),
    TeorikMWh   = Table.AddColumn(UretimMWh, "TeorikMWh", each [TeorikKw] / 6 / 1000, type number),
    KayipMWh    = Table.AddColumn(TeorikMWh, "KayipMWh", each List.Max({[TeorikKw] - [UretimKw], 0}) / 6 / 1000, type number),
    FazlaMWh    = Table.AddColumn(KayipMWh, "FazlaUretimMWh", each List.Max({[UretimKw] - [TeorikKw], 0}) / 6 / 1000, type number),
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
                        kenar = {0, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 20, 30},
                        i = List.Count(List.Select(kenar, each _ <= v)) - 1
                    in i, Int64.Type),
    Aralik      = Table.AddColumn(AralikSira, "RuzgarAraligi", each
                    let kenar = {0, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 20, 30}
                    in Text.From(kenar{[RuzgarAraligiSira]}) & "-" & Text.From(kenar{[RuzgarAraligiSira] + 1}) & " m/s", type text),
    Birlesik    = Table.NestedJoin(Aralik, {"SaatAnahtari"}, PTF, {"SaatAnahtari"}, "P", JoinKind.LeftOuter),
    Acilmis     = Table.ExpandTableColumn(Birlesik, "P", {"PTF_TL_MWh"}),
    KayipTL     = Table.AddColumn(Acilmis, "KayipTL", each [KayipMWh] * [PTF_TL_MWh], type number),
    UretimTL    = Table.AddColumn(KayipTL, "UretimTL", each [UretimMWh] * [PTF_TL_MWh], type number),
    Sonuc       = Table.RemoveColumns(UretimTL, {"ZamanMetin", "DurusMu"})
in
    Sonuc


// ---------------------------------------------------------------------
// SORGU 5: Alarm  (Python'un ürettiği önerilen senaryo (S2) alarm olayları)
//   Dosya: outputs/alarm_olaylari.csv — VeriKlasoru'nun bir üst klasöründeki outputs\
// ---------------------------------------------------------------------
let
    Yol         = Text.BeforeDelimiter(VeriKlasoru, "data\", {0, RelativePosition.FromEnd}) & "outputs\alarm_olaylari.csv",
    Kaynak      = Csv.Document(File.Contents(Yol), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Basliklar   = Table.PromoteHeaders(Kaynak, [PromoteAllScalars = true]),
    Tipler      = Table.TransformColumnTypes(Basliklar, {
                    {"baslangic", type datetime}, {"bitis", type datetime}, {"alarm_zamani", type datetime},
                    {"kayit", Int64.Type}, {"sure_saat", type number},
                    {"kayip_mwh", type number}, {"kayip_tl", type number},
                    {"alarm_sonrasi_kayip_mwh", type number}, {"alarm_sonrasi_kayip_tl", type number},
                    {"onlenebilir_mwh_baz", type number}, {"onlenebilir_tl_baz", type number},
                    {"kendiliginden_duzelen", type logical}}, "en-US"),
    AlarmTarihi = Table.AddColumn(Tipler, "AlarmTarihi", each Date.From([alarm_zamani]), type date)
in
    AlarmTarihi
