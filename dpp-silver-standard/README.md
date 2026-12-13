# DPP Silver Standard

Repozitář Silver guildy pro projekt **Pražská doprava v MS Fabric** v předmětu **4IT433**. Guilda navrhuje společný datový model ve třetí normální formě (3NF) a pravidla pro čištění, propojování a historizaci dat z Bronze. Jednotlivé squady podle standardu implementují Silver ve svých prostředích Fabric.

| Údaj | Hodnota |
|---|---|
| Verze standardu | `2.0` · návrh k revizi před zveřejněním |
| Aktuální fáze | Milník 5 · Silver II |

## Aktuální stav k 13. 12. 2026

- **14. 12. · Silver II.** Návrh Silver V2 propojuje sjednocený 3NF model, katalog s kontrolami DQ, business definice, pokrytí 15 otázek a požadavky na Bronze. [Standard V2](01-definice-standardu.md) · [Issue #5](https://github.com/leonidfilippov/dpp-silver-standard/issues/5)
- **K potvrzení.** Časová zóna Azure SQL, konečný stav vymáhání a časová účinnost storna nebo vratky. Aktuální Silver model nemá závislost na Golemiu a otázku 9 vede mimo svůj rozsah. [Přehled otevřených rozhodnutí](01-definice-standardu.md#8-ověření-a-otevřená-rozhodnutí)
- **21. 12. · Silver III.** Squady implementují Silver pro vybranou business oblast. [Harmonogram](harmonogram.md)

## Dokumentace

| Soubor | Obsah |
|---|---|
| [Standard Silver V2](01-definice-standardu.md) | Návrh pravidel pro názvy, datové typy, klíče, deduplikaci, kvalitu, historizaci a pseudonymizaci. |
| [Jednotný datový model Silver](06-datovy-model-silver.md) | Relační model, Silver Table Catalog, business definice a pokrytí otázek. |
| [Požadavky na Bronze](03-pozadavky-na-bronze.md) | Vstupy pro Silver, metadata a uchování změn. |
| [Business otázky DPP](05-business-otazky-final.md) | Návrh otázek, zdroje, priority core/optional a požadavky na ingest. |
| [Otevřené body k definicím](Otev%C5%99en%C3%A9%20body%20z%20v%C3%BDstup%C5%AF%20-%20miln%C3%ADk3.md) | Připomínky k výpočtům a rozhodnutí potřebná pro Silver V2. |
| [Harmonogram](harmonogram.md) | Projektové milníky a termíny guildy a squadů. |

[Verze 0.1](https://github.com/leonidfilippov/dpp-silver-standard/blob/24ad16982fcaade2e1defe5802d5ff68f408caee/01-definice-standardu.md) je archivní návrh před V2. Platnost V2 navazuje na schválení a zveřejnění.

## Projektové podklady

V adresáři [Podklady a materialy](Podklady%20a%20materialy) je zadání projektu, zadání prvního milníku, [Review 4](Podklady%20a%20materialy/Guildy_a_squady_review4.pdf), [business význam dat](Podklady%20a%20materialy/Co_data_znamenaji_pro_DPP_Silver.pdf) a [fyzické schéma Fabric SQL](Podklady%20a%20materialy/source_database_schema.md).

## Výstupy analýzy

### Milnik2 – volba modelu a profilování

- [Srovnání datových modelů](V%C3%BDstupy%20anal%C3%BDzy/Milnik2/02-srovnani-modelu.md) a [zjištění z profilování v Bronze](V%C3%BDstupy%20anal%C3%BDzy/Milnik2/04-zjisteni-z-dat.md).
- Analýzy squadů: [T10 – 3NF (Inmon)](V%C3%BDstupy%20anal%C3%BDzy/Milnik2/Silver_T10_3NF_tym4_v3.pdf), [T11 – Data Vault](V%C3%BDstupy%20anal%C3%BDzy/Milnik2/Silver_T11_DataVault.pdf), [T12 – Kimball](V%C3%BDstupy%20anal%C3%BDzy/Milnik2/T12_Kimball_Silver.pdf) a [T13 – pravidla Silver](V%C3%BDstupy%20anal%C3%BDzy/Milnik2/N%C3%A1vrh%20pravidel%20Silver%20%E2%80%93%20t%C3%BDm%20T13.pdf).

### Milnik3 – návrhy pro Silver I

- [Squad 1 – přepravní kontroly a pohledávky](V%C3%BDstupy%20anal%C3%BDzy/Milnik3/DB%20-%20P%C5%99epravn%C3%AD%20kontroly%2C%20pohled%C3%A1vky%20a%20kvalita%20dat.md)
- [Squad 2 – mobilní aplikace a prodej jízdenek](V%C3%BDstupy%20anal%C3%BDzy/Milnik3/DB%20-%20mobiln%C3%AD%20aplikace%20a%20prodej%20j%C3%ADzdenek_V1.md)
- [Squad 3 – doprava, prostorové a časové souvislosti](V%C3%BDstupy%20anal%C3%BDzy/Milnik3/DB%20-%20Doprava%2C%20prostorov%C3%A9%20a%20%C4%8Dasov%C3%A9%20souvislosti.md)
- [Squad 4 – business definice](V%C3%BDstupy%20anal%C3%BDzy/Milnik3/Business_definice.md)
- [AI review a podklady pro prezentaci](V%C3%BDstupy%20anal%C3%BDzy/Milnik3/Silver%20I%20kontrola%20v%C3%BDstup%C5%AF%20squad%C5%AF%20a%20podklady%20pro%20prezentaci.pdf)
- [Odpovědi pro Git a Governance](V%C3%BDstupy%20anal%C3%BDzy/Milnik3/odpovedi%20skupine%20GIT.md)
