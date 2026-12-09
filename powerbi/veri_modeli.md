# Veri Modeli

Yıldız şemaya yakın, sade bir model: bir tarih boyutu, bir ana olgu tablosu (Scada),
iki yardımcı olgu tablosu (PTF, Alarm).

```mermaid
erDiagram
    Tarih ||--o{ Scada : "Date → Tarih"
    Tarih ||--o{ PTF : "Date → Tarih"
    Tarih ||--o{ Alarm : "Date → AlarmTarihi"
    Tarih {
        date Date PK
        int Yil
        int AyNo
        string AyAdi
        string AyKisa
        int Ceyrek
    }
    Scada {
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
    }
    PTF {
        date Tarih FK
        datetime SaatAnahtari
        number PTF_TL_MWh
    }
    Alarm {
        datetime alarm_zamani
        date AlarmTarihi FK
        number sure_saat
        number alarm_sonrasi_kayip_mwh
        number onlenebilir_tl_baz
        bool kendiliginden_duzelen
    }
```

## Tablolar

| Tablo | Tür | Satır (2018) | Tanecik | Kaynak |
|---|---|---|---|---|
| Scada | Olgu | 50.530 | 10 dakika | `T1.csv` + PTF birleştirmesi (Power Query) |
| PTF | Olgu | 8.760 | 1 saat | `PTF-01012018-31122018.xlsx` |
| Alarm | Olgu | 49 | Alarm olayı | `outputs/alarm_olaylari.csv` (Python) |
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
