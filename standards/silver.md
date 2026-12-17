# Standard vrstvy Silver

| Údaj | Hodnota |
| --- | --- |
| Projekt | Pražská doprava v MS Fabric · 4IT433 |
| Verze | 2.0 · Milník 5 / Silver II |
| Datum revize | 13. 12. 2026 |
| Autor | guilda Silver, technická pravidla ve Fabricu ve spolupráci s guildou Git |

Jeden dokument pro celý standard Silver. Nahrazuje technická pravidla Silver v0.1 i samostatné podklady ve složce `dpp-silver-standard/`. Obsahuje pravidla (kap. 1–8), datový model a katalog tabulek (kap. 9–10), registr pravidel kvality dat (kap. 11), business definice a pokrytí otázek (kap. 12–13), požadavky na Bronze (kap. 14) a otevřené body (kap. 15). Pojmenování se řídí [pojmenovani_tabulek.md](pojmenovani_tabulek.md), přístupy a klasifikace [governance.md](governance.md), vstupy [bronze.md](bronze.md).

## Obsah

1. [Rozsah a model](#1-rozsah-a-model)
2. [Pojmenování](#2-pojmenování)
3. [Datové typy, časy a formáty](#3-datové-typy-časy-a-formáty)
4. [Klíče, deduplikace a číselníky](#4-klíče-deduplikace-a-číselníky)
5. [Kvalita dat a karanténa](#5-kvalita-dat-a-karanténa)
6. [Historizace](#6-historizace)
7. [Pseudonymizace a ochrana osobních údajů](#7-pseudonymizace-a-ochrana-osobních-údajů)
8. [Notebook a běh](#8-notebook-a-běh)
9. [Datový model](#9-datový-model)
10. [Silver Table Catalog](#10-silver-table-catalog)
11. [Registr pravidel DQ](#11-registr-pravidel-dq)
12. [Business definice](#12-business-definice)
13. [Pokrytí business otázek](#13-pokrytí-business-otázek)
14. [Požadavky na Bronze](#14-požadavky-na-bronze)
15. [Ověření a otevřená rozhodnutí](#15-ověření-a-otevřená-rozhodnutí)
16. [Podklady](#16-podklady)

## 1. Rozsah a model

### 1.1 Působnost

Standard stanoví pravidla pro implementaci vrstvy Silver v týmech projektu DPP. Silver z ověřených vstupů Bronze vytváří typově správné, deduplikované a propojené tabulky pro analýzu.

Silver II pokrývá 15 business otázek. Jako core jsou v katalogu označeny otázky **1, 5, 6, 8 a 11**. Používají se interní zdroje, statická data GTFS a PID a další vstupy uvedené v katalogu. Golemio a původní otázka 9 jsou mimo rozsah Silver II. [Pokrytí business otázek](#13-pokrytí-business-otázek)

### 1.2 Datový model

- Datové tabulky musí odpovídat sjednocenému modelu ve 3NF. Zrno a klíč každé tabulky určuje Silver Table Catalog.
- Pokud výpočet spojuje nezávislé vztahy, například platby a vratky k pohledávce, každá větev se musí nejprve agregovat na společné zrno. Opakované business výpočty mohou být ve sdíleném dotazu nebo standardním pohledu SQL endpointu.

[Sjednocený relační model](#92-detailní-jednotný-relační-model) · [Silver Table Catalog](#10-silver-table-catalog)

### 1.3 Zpracování a kapacita

- Silver musí být reprodukovatelná z ověřených dávek Bronze. Před zpracováním se v `meta.run_log` ověří dokončení běhů a dostupnost vstupů. Stejná data a konfigurace musí vést ke stejnému výsledku.
- Transformace musí běžet v Python noteboocích s Polars nebo DuckDB a zápisem přes Delta Lake. Tým musí dodržet limit 5 % denní kapacity. Spark a Materialized Lake Views jsou zakázané.

Technická pravidla běhu jsou v [kap. 8](#8-notebook-a-běh). [Review 4](https://github.com/leonidfilippov/dpp-silver-standard/blob/f1657f86553d1a276e4af87f96d6729cf4a1b9ef/Podklady%20a%20materialy/Guildy_a_squady_review4.pdf) · [Projektové zadání](https://github.com/leonidfilippov/dpp-silver-standard/blob/f1657f86553d1a276e4af87f96d6729cf4a1b9ef/Podklady%20a%20materialy/Zadani_projektu_v4.docx)

## 2. Pojmenování

### 2.1 Schémata a tabulky

Používají se schémata `bronze`, `silver` a `meta`. Názvy musí být v `snake_case` a bez diakritiky. Převzatá entita zachovává název zdrojové tabulky v malých písmenech, pokud katalog neurčuje odvozenou entitu. Prefixy `silver_` a `meta_` se v názvu nepoužívají, vrstvu určuje schéma.

| Objekt | Tvar názvu | Příklad |
| --- | --- | --- |
| Vstupní tabulka | `bronze.<entita>` | `bronze.platba` |
| Datová tabulka | `silver.<entita>` | `silver.platba` |
| Číselník | `silver.ref_<význam>` | `silver.ref_payment_method` |
| Mapovací tabulka | `silver.map_<zdroj>_to_<cíl>` | `silver.map_app_user_to_passenger` |
| Tabulka SCD2 | Přípona `_hist` | `silver.gtfs_route_hist` |
| Tabulka se zrnem snímku | Přípona `_snap` | `silver.<entita>_snap` |
| Karanténa Silver | `silver.quarantine_<tabulka>` | `silver.quarantine_platba` pro `silver.platba` |
| Metadatová tabulka | `meta.<účel>` | `meta.dq_results` |

Karanténa se umisťuje do schématu cílové tabulky. Prefixy `ref_` a `map_` se používají jen ve schématu `silver`. [Konvence pojmenování tabulek](pojmenovani_tabulek.md#tabulky) · [Review 4, strana 10](https://github.com/leonidfilippov/dpp-silver-standard/blob/f1657f86553d1a276e4af87f96d6729cf4a1b9ef/Podklady%20a%20materialy/Guildy_a_squady_review4.pdf#page=10)

### 2.2 Sloupce a vazby

| Účel | Konvence | Příklad |
| --- | --- | --- |
| Klíč | `_sk` pro technický klíč, `_id` pro business identifikátor, `_key` pro pseudonym | `payment_sk`, `payment_id`, `passenger_key` |
| Odvozená hodnota | `_at` pro okamžik v UTC, `_date` pro datum, `_amount` pro částku | `payment_at`, `due_date`, `payment_amount` |
| Místní datum a hodina odvozené z okamžiku | `<událost>_local_date`, `<událost>_local_hour` | `payment_local_date` |
| Čas GTFS jako sekundy od začátku provozního dne | `<událost>_time_sec` | `departure_time_sec` |
| Příznak | `is_` nebo `has_` | `is_outside_validity` |
| Původní hodnota po mapování | `_raw` podle klasifikace sloupce | `channel_raw` |

Cizí klíč musí mít stejný název jako klíč v cílové tabulce. Vazba na složený klíč musí používat všechny jeho části. Transformace musí dokumentovat přejmenování zdrojových sloupců použitých jako cílové klíče nebo jako okamžiky v UTC. [Konvence pojmenování sloupců](pojmenovani_tabulek.md#sloupce)

### 2.3 Technické údaje a původ dat

| Údaj | Typ | Význam |
| --- | --- | --- |
| `_source` | `string` | Hlavní zdroj vstupního záznamu, převzatý z Bronze. |
| `_run_id` | `string` (UUID) | Identifikátor vstupního běhu Bronze pro hlavní zdroj. |
| `_ingested_at` | `timestamp` v UTC | Čas načtení hlavního vstupu do Bronze. Text ISO 8601 z Bronze se převede na timestamp. |
| `_dq_issues` | `string` | Kódy méně závažných porušení oddělené `;`. Hodnota `NULL` značí řádek bez nálezu. |
| `_valid_from`, `_valid_to` | `timestamp` | Interval platnosti verze SCD2 podle [kapitoly 6](#6-historizace). |
| `_is_current` | `boolean` | Příznak aktuální verze SCD2. Platí `_is_current = (_valid_to IS NULL)`, soulad hlídá pravidlo `hist_current_flag_mismatch`. [Review 4, strana 9](https://github.com/leonidfilippov/dpp-silver-standard/blob/f1657f86553d1a276e4af87f96d6729cf4a1b9ef/Podklady%20a%20materialy/Guildy_a_squady_review4.pdf#page=9) |
| `_tz_verified` | `boolean` | Příznak ověření časové zóny u zdrojů s nejistou interpretací času. `false`, dokud není zóna zdroje ověřená. |
| `run_id` v `meta.run_log`, `meta.dq_results` a `meta.dq_issue` | `string` | Identifikátor běhu, který provedl zápis nebo kontrolu. |

Tabulky `meta.run_log` a `meta.sources` jsou společné s Bronze a jejich strukturu určuje [standard Bronze](bronze.md#6-metadata). Silver do nich zapisuje podle stejných pravidel.

U odvozené tabulky se musí zdokumentovat hlavní vstup. Log transformačního běhu musí zachytit identifikátory všech použitých vstupních dávek.

## 3. Datové typy, časy a formáty

### 3.1 Typy a normalizace hodnot

| Údaj | Pravidlo |
| --- | --- |
| Okamžik | Ukládá se jako Delta `timestamp` v UTC. Pro analýzy po dnech a hodinách se odvozují `_local_date` (`date`) a `_local_hour` (`int`) v `Europe/Prague`. |
| Kalendářní datum | Ukládá se jako `date` v místním kalendáři a nepřevádí se. Podle místního data se posuzuje splatnost, tarifní lhůta, svátek a platnost oprávnění revizora. |
| Čas GTFS (i přes 24:00) | Ukládá se jako `int`, sekundy od začátku provozního dne, přípona `_time_sec`. |
| Částka | Ukládá se jako `decimal(18,2)` s doloženou měnou. Pokud zdroj měnu neuvádí a hodnoty jsou doloženě v CZK, do řádku se doplní CZK a výchozí měna se zapíše do datového slovníku. |
| Text a kód | Okrajové mezery se oříznou. Prázdný text se mapuje na `NULL`. Zdrojová ID se uchovávají v původním formátu včetně úvodních nul a velikosti písmen. Výjimkou je normalizované číslo linky podle modelu. |
| Boolean | `A`, `Y`, `1` a `true` se mapují na `true`. `N`, `0` a `false` se mapují na `false`. Ostatní hodnoty vyhodnotí pravidlo `bool_unknown`. |
| Čas načtení | `_ingested_at` z Bronze se převádí z ISO 8601 na UTC timestamp. Pro starší dávku bez `_ingested_at` se použije původní `_loaded_at` podle vstupního kontraktu. Existující timestamp v UTC se převezme přímo. |

### 3.2 Převod času podle zdroje

Bronze čas nepřevádí. Čas se převádí jen jednou, a to v Silver. Zóna zdroje se čte z `meta.sources` (`source`, `source_timezone`, `tz_verified`), v kódu notebooku napevno není.

| Zdroj | Pravidlo |
| --- | --- |
| Fabric SQL | Podle profilace se časy bez uvedené zóny vykládají v `Europe/Prague`. Okamžik kontroly se sestaví z `INSPECTION_DATE` a `INSPECTION_TIME`. Pokud má načtený čas technické datum 1970, použije se jeho časová složka a ověří se skutečné datum kontroly. |
| Azure SQL | V `meta.sources` se eviduje `source_timezone` a stav ověření. Do potvrzení zóny se musí zachovat původní hodnota. Při pracovním převodu se nastaví `_tz_verified = false`. Časově citlivý výsledek se podle dopadu vykáže jako nejistý nebo nevyhodnotitelný. [Podmínka ověření](#152-otevřené-body) |
| Open-Meteo | Hodinové pozorování se spojuje přes UTC hodinu a určený měřicí bod. Zóna musí být doložena parametrem nebo kontraktem požadavku. Chybějící doložení se eviduje v DQ. |
| GTFS a PID | Uchovává se datum pozorovaného snímku. Provozní data zůstávají místními daty. Rozsah modelu Silver II vychází ze statických snímků linek, zastávek a dopravců. Soubory `stop_times` a `trips` ani tabulka `silver.stop_passage` do tohoto modelu nespadají. |

### 3.3 Změna letního a zimního času

- U zdroje s ověřenou místní zónou se neexistující čas eviduje pravidlem `dst_nonexistent_hour` a dvojznačný čas pravidlem `dst_repeated_hour`.
- Pokud výpočet vyžaduje přesný okamžik a dostupné údaje jej neurčují, výsledek musí být označen jako nejistý. Případná náhradní interpretace se musí popsat v tabulkovém pravidle.

## 4. Klíče, deduplikace a číselníky

### 4.1 Klíč tabulky

Klíč zápisu musí odpovídat zrnu v katalogu. Zdrojové neosobní klíče se uchovávají, pokud jsou potřebné pro vazby nebo dohledání původu. Osobní identifikátory podléhají [kapitole 7](#7-pseudonymizace-a-ochrana-osobních-údajů).

### 4.2 Deterministický technický klíč a hash obsahu

Odvozený technický klíč se počítá pomocí SHA-256. Vstupem je zpráva v UTF-8 bez BOM serializovaná tímto způsobem.

```python
json.dumps(["v1", domain, values], ensure_ascii=False, separators=(",", ":"))
```

- `domain` je stabilní identifikátor entity a `values` je pole normalizovaných řetězců v pořadí složek business klíče podle katalogu. Zápis a všechny vazby musí použít stejný formát. Příklad zprávy je `["v1","ticket_sale",["TS_123"]]`.
- Celočíselné ID se zapisuje jako desetinný řetězec bez úvodních nul. Textové ID se ořízne a zachová velikost písmen. Částka má měřítko podle kontraktu, datum tvar `YYYY-MM-DD` a okamžik UTC tvar `YYYY-MM-DDTHH:MM:SS.ffffffZ`. Chybějící povinnou složku zachytí `key_incomplete`.
- Hash obsahu řádku se počítá samostatně pomocí SHA-256. Po čištění a pseudonymizaci se použijí deterministicky seřazené obchodní atributy s explicitním `null`. Technické časy, ID běhů a DQ příznaky se z výpočtu vynechávají. Hash obsahu slouží k detekci změn a k rozhodnutí shody při deduplikaci. Pro pseudonymy se používá [HMAC](#72-pseudonymizace-hmac).

### 4.3 Deduplikace a zápis

Shodné řádky se sloučí. U různých verzí se stejným klíčem se použijí kritéria v tomto pořadí.

1. Doložený čas verze.
2. Čas načtení `_ingested_at`.
3. Pořadí stavů, pokud je pro tabulku předem stanoveno.
4. Lexikograficky nejmenší hash obsahu.

Pokud mezi rozdílnými řádky rozhodlo pomocné kritérium, zapíše se `dup_tiebreak`. Aktualizované tabulky se musí zapisovat pomocí `MERGE` nebo deterministickou náhradou dotčené části podle zrnitosti. Jednorázové entity Fabric SQL se sestaví z Bronze jako celek. Opakování téhož vstupu musí zachovat počty řádků i verzí.

### 4.4 Prodej a pozorované stavy

- `silver.ticket_sale` musí obsahovat jeden řádek na `ticket_sale_id`. První pozorované `CREATED_AT` se uchovává samostatně pro výpočet zpoždění.
- `silver.ticket_sale_status_observation` musí obsahovat jeden doložený stav na prodej a dávku. Aktuální stav se odvozuje z těchto pozorování.
- `UPDATED_AT` označuje změnu záznamu. Účinný čas storna nebo vrácení musí být podložen konkrétní událostí.

### 4.5 Číselníky a mapování zdrojů

| Objekt | Požadavek |
| --- | --- |
| Číselník | Musí obsahovat jednoznačný kód a popis. Pořadí nebo další atributy se vedou podle použití v modelu. Neznámá hodnota se zaznamená jako `ref_unknown`. Uložení původního kódu podléhá klasifikaci. Kód dokumentu `NONE` se použije pouze při doloženém významu „bez dokladu“. |
| Mapa | Musí uchovat zdrojový klíč, metodu a jeden výsledek `matched`, `ambiguous` nebo `unmatched` na stanovené zrno. Analytický JOIN používá pouze potvrzený cíl. |
| Mapování lokace | Linky se párují podle čísla a druhu dopravy. Interní zastávka se propojuje s uzlem PID podle typu klíče, jeho hodnoty a kontextu. |

[Detailní relační model a podmínky vazeb](#92-detailní-jednotný-relační-model)

## 5. Kvalita dat a karanténa

### 5.1 Povinné kontroly kvality

Před zápisem se musí u každé tabulky ověřit unikátnost klíče, povinné hodnoty, typy, rozhodné vazby, hodnoty číselníků a očekávaný objem dávky. Každé aktivní pravidlo musí mít jednoznačný kód v `snake_case`, cílovou tabulku, podmínku, závažnost, reakci a odpovědnou doménu. Každá oprava dat musí mít pravidlo v `meta.dq_rule`. Opravy a prahy bez doloženého podkladu zůstávají k ověření. [Kontroly jednotlivých tabulek](#10-silver-table-catalog) · [Registr pravidel DQ](#11-registr-pravidel-dq)

### 5.2 Reakce při porušení pravidla

| Situace nebo pravidlo | Reakce |
| --- | --- |
| Chybějící klíč nebo nepřevoditelná povinná hodnota | Řádek se přesune do karantény cílové tabulky a uloží se výsledek kontroly. |
| Vadná nepovinná hodnota, `bool_unknown` nebo `ref_unknown` | Cílová hodnota je `NULL` a zapíše se DQ varování. Původní hodnota se uchovává podle klasifikace. |
| `orphan_fk`, kontrola mimo platnost revizora nebo `dup_tiebreak` | Použitelný řádek zůstane v Silver s varováním. Potvrzené vazby se ve výpočtu vyhodnocují samostatně. |
| `hist_overlap` nebo více otevřených verzí | Použití dotčené časové vazby se pozastaví do opravy intervalů. |
| `volume_anomaly` | Zápis dotčené tabulky se zastaví, pipeline skončí chybou s upozorněním a selhání se zaznamená v logu. Bronze se načítá dál. Práh musí vycházet z očekávané dávky. |
| Neobvyklá cena jízdenky | Zapíše se DQ nález. Automatickou změnu částky lze provést až po doložení jednotky a pravidla. |
| Nesoulad předepsané částky se zůstatkem pohledávky | Ověří se platby a výsledek reklamace. Doložené snížení po uznané reklamaci je očekávaný obchodní stav. |

### 5.3 Evidence pravidel a výsledků

| Výstup | Zrno a povinný obsah |
| --- | --- |
| `meta.dq_rule` | Jedno pravidlo pro jednu cílovou tabulku (klíč `rule_id` + `target_table`): `rule_id`, cílová tabulka a sloupec, popis, podmínka (výraz nebo práh), závažnost (`warning`, `quarantine`, `block`), reakce, odpovědná doména, příznak aktivní. |
| `meta.dq_results` | Běh × tabulka × pravidlo: `run_id` běhu Silver, `rule_id`, počet zkontrolovaných řádků, počet selhání, čas vyhodnocení. |
| `meta.dq_issue` | Běh × pravidlo × zdrojová tabulka × klíč řádku × verze. Detail pro otázku 14 s odkazem na konkrétní dávku nebo karanténu. |

Logy a výsledky DQ obsahují kódy, počty a povolené technické klíče. Při vyhodnocení otázky 14 se samostatně vykazuje počet nálezů, dotčených řádků a dotčených částek.

### 5.4 Zápis do karantény a přístup

- Vyřazené řádky se zapisují do `silver.quarantine_<tabulka>` ve schématu cílové tabulky. Záznam musí obsahovat klíč a verzi řádku, `rule_id`, `run_id` běhu Silver, důvod vyřazení, obsah řádku a odkaz na zdroj pro opakované zpracování.
- Karanténa může obsahovat osobní údaje. Přístup se omezuje jednotlivě na každé tabulce karantény stejně jako u původních hodnot v Bronze. Před předáním se účtem analytika ověří přístup k povolené tabulce Silver a odepření přístupu ke karanténě.

[Pravidla Governance pro přístupy](governance.md#kdo-vidí-co)

## 6. Historizace

### 6.1 Interval platnosti SCD2

Klíčem verze je identita entity a `_valid_from`. Platnost se vyjadřuje intervalem `[_valid_from, _valid_to)` se zahrnutým začátkem a vyloučeným koncem. Otevřená verze má v `_valid_to` hodnotu `NULL` a `_is_current = true`. Při změně se konec předchozí verze nastaví na začátek nové verze a její `_is_current` na `false`.

Časový JOIN musí spojit stejnou identitu a vybrat verzi, jejíž interval obsahuje okamžik události `t`.

```sql
_valid_from <= t AND (_valid_to IS NULL OR t < _valid_to)
```

Kontrola DQ musí pro každou identitu ověřit, že se intervaly nepřekrývají, uzavřené intervaly mají kladnou délku, nejvýše jedna verze je otevřená a `_is_current` odpovídá `_valid_to IS NULL`.

### 6.2 Historizace podle zdroje

| Vstup | Pravidlo |
| --- | --- |
| Fabric SQL | Historie se rekonstruuje z datovaných událostí jednorázového vstupu Bronze. Příklady jsou vystavení pohledávky, platba, krok vymáhání a rozhodnutí o reklamaci. Údaj bez data změny se vykazuje jako stav k datu snímku. |
| Revizoři | Převzít zdrojové období platnosti oprávnění a porovnávat s ním místní datum kontroly. |
| GTFS | Porovnat hash obsahu linek, zastávek, dopravců a vazeb linka–dopravce mezi dvěma snímky. Zaniklou entitu nebo vazbu lze uzavřít pouze na základě úplného novějšího snímku. Vazby se vyhodnocují vůči stejnému snímku jako cílové entity. Přiřazení první dostupné verze k dřívější události se označí jako aproximace. |
| Seznam zastávek PID | Použít nejnovější úplný snímek z Bronze podle `_snapshot_date`, bez SCD2. Tabulky se z něj vždy sestaví celé, starší snímek zůstává v Bronze. Uzel a nástupiště mají vlastní zrno. |
| `APP_USER` | Dvě plné dávky umožňují odvodit verze profilu od okamžiku pozorované změny. Pokrytí historického profilu závisí na úplnosti obou dávek. |
| `TICKET_SALE` a `APP_EVENT` | Prodej má pozorování po dávkách. Událost aplikace má vlastní doložený čas. Mezistav mezi dávkami se vykazuje pouze, pokud jej dokládá událost. |

## 7. Pseudonymizace a ochrana osobních údajů

### 7.1 Klasifikace a zpracování sloupců

Kontroly DQ vyžadující původní hodnoty a párování identit probíhají nad Bronze s omezeným přístupem. Přenos do analytické vrstvy se řídí YAML klasifikací a schválenou metodou zpracování sloupce. Pseudonymy se počítají až v Silver, původní hodnoty zůstávají jen v Bronze. Stabilní osobní identifikátory, včetně `PERSON_SK`, `PERSON_CRM_ID` a identifikátorů revizora (`INSPECTOR_SK`, `BADGE_NO`, `EMPLOYEE_NO`), zůstávají v původní podobě v omezeném prostoru. Datum narození se zobecňuje na rok. Volný text se z analytické tabulky vynechá nebo se z něj bezpečně odvodí potřebný údaj. [Klasifikace Governance](governance.md#1-klasifikace-sloupců)

### 7.2 Pseudonymizace HMAC

| Výstupní klíč | Doména | Vstup a normalizace |
| --- | --- | --- |
| `passenger_key` | `passenger` | `CESTUJICI.PERSON_SK` a odkazující `PREPRAVNI_KONTROLA.PERSON_ID`. Celočíselný vstup se převádí na desetinný řetězec bez úvodních nul. |
| `app_user_key` | `app_user` | `APP_USER_ID` v textovém formátu. Oříznou se okrajové mezery a zachová se velikost písmen. Před nasazením se musí ověřit jednoznačnost po normalizaci. |
| `inspector_key` | `inspector` | `REVIZOR.INSPECTOR_SK` a odkazující `PREPRAVNI_KONTROLA.INSPECTOR_SK`. Normalizace jako u `passenger_key`. `inspector_sk` se do Silver nepřenáší. |

Vstupem HMAC-SHA256 je zpráva v UTF-8 bez BOM serializovaná tímto způsobem.

```python
json.dumps(["v1", domain, value], ensure_ascii=False, separators=(",", ":"))
```

- Výstup má 64 malých hexadecimálních znaků. Chybějící vstup se vykáže jako nález DQ.
- Transformace v jednom squadu používají stejný tajný klíč. Klíč je v Azure Key Vault a notebook ho čte přes `notebookutils.credentials.getSecret` pod identitou workspace nebo pipeline. Klíč nikdy není v kódu, v parametrech, ve výstupu buňky ani v logu.
- Klíč se v běžném provozu nemění, stejný vstup dává vždy stejný pseudonym. Změna klíče nebo formátu vyžaduje společný přepočet klíčů i vazeb z Bronze.

### 7.3 Párování účtu a cestujícího

1. Účet se páruje na cestujícího přes `PERSON_CRM_ID`.
2. Pokud CRM ID účtu chybí, může se použít úplná a jednoznačná shoda jména, příjmení a data narození. U jména se sjednotí velikost písmen, diakritika a mezery. Zástupná data narození se vyloučí.
3. Výsledek se zapíše do `silver.map_app_user_to_passenger`. Potvrzená shoda má vyplněný `passenger_key`. U výsledků `ambiguous` a `unmatched` má `passenger_key` hodnotu `NULL`. U jedné osoby je přípustných více účtů.

### 7.4 Přístup a ověření oprávnění

Analytik čte povolené pseudonymizované tabulky. Přístupy k původním osobním údajům v Bronze, ke karanténě a k tajnému klíči se omezují podle Governance. Přístupy podle matice rolí nastavuje DataOps / Governance přes OneLake security. Před zpřístupněním se musí ověřit oprávnění účtem analytika. `error_message` v `meta.run_log` ani `meta.dq_results` nesmí obsahovat hodnoty z osobních sloupců (pravidlo `pii_in_log`). [Pravidla přístupu Governance](governance.md#kdo-vidí-co)

## 8. Notebook a běh

- Python notebook bez Sparku. Knihovny (`polars`, `duckdb`, `deltalake`) jsou v prostředí `env_python`, neinstalují se v notebooku.
- Silver čte jen z `bronze.*` a `Files/`. Ke zdroji se nikdy nepřipojuje.
- Přírůstkově se čte podle `_ingested_at` s watermarkem v `meta.watermarks`. Hodnota z Bronze (nebo náhradní `_loaded_at`) se převede na timestamp v UTC před porovnáním `>=`. Duplicity odstraní MERGE.
- Klíč MERGE odpovídá zrnu: entita, u `_hist` entita a `_valid_from`, u `_snap` entita a datum snímku.
- Silver musí jít kdykoli celý znovu sestavit z Bronze. Data v Silver se ručně neupravují.
- Tabulky z Fabric SQL se sestaví jednou z Bronze jako celek, bez MERGE. Historie se u nich rekonstruuje podle [§ 6.2](#62-historizace-podle-zdroje).
- Každý běh zapíše do `meta.run_log` jeden řádek za cílovou tabulku, stejně jako Bronze.
- Při chybě notebook zapíše `FAILED` do `meta.run_log` a chybu znovu vyhodí, aby selhala i pipeline.
- Silver pipeline se spouští až po doběhnutí Bronze.
- Převod času, HMAC, normalizace textu, vyhodnocení DQ pravidel a zápis logu jsou sdílené funkce v `nb_common`.

## 9. Datový model

Společný model ve 3NF pro Silver II. Katalog přebírá návrhy tří domén a sjednocuje jejich vazby. Názvy tabulek a klíčů v modelu označují logické objekty, jejich fyzickou podobu určují kapitoly 2–8. Model vychází z doménových návrhů a business definic z Milníku 3, business otázek, fyzického schématu Fabric SQL a kontroly výstupů squadů ([kap. 16](#16-podklady)).

### 9.1 Společný ER diagram

```mermaid
erDiagram
    CESTUJICI o|--o{ KONTROLA : identita
    REVIZOR o|--o{ KONTROLA : proveruje
    KONTROLA ||--o{ POHLEDAVKA : vznik
    POHLEDAVKA ||--o{ PLATBA : uhrada
    POHLEDAVKA ||--o{ KROK_VYMAHANI : vymahani
    KONTROLA ||--o{ REKLAMACE : spor
    REKLAMACE ||--o{ VRATKA : vysledek
    PLATBA ||--o{ VRATKA : puvodni_uhrada
    CESTUJICI o|--o{ MAPA_IDENTITY : shoda
    UCET ||--|| MAPA_IDENTITY : vyhodnoceni
    UCET ||--o{ VERZE_PROFILU : historie
    UCET o|--o{ RELACE : aktivita
    RELACE ||--o{ UDALOST : obsahuje
    PRODEJ o|--o{ UDALOST : odkaz
    PRODEJ ||--o{ STAV_PRODEJE : pozorovani
    LINKA o|--o{ KONTROLA : lokace
    LINKA o|--o{ PRODEJ : lokace
    UZEL_PID o|--o{ KONTROLA : pres_mapu
    UZEL_PID o|--o{ PRODEJ : pres_mapu
    UZEL_PID o|--o{ PODNET : pres_mapu
```

### 9.2 Detailní jednotný relační model

Detailní schéma rozepisuje klíče a mapovací tabulky potřebné k propojení tří domén. **PK** označuje klíč řádku, více značek PK v jednom objektu tvoří složený klíč. **FK** označuje logickou vazbu, kterou lze vyhodnotit i při transformaci nebo v pohledu. Plná čára v detailním schématu označuje vazbu, jejíž FK je součástí PK potomka. Zbývající atributy a zdroje popisuje katalog ([kap. 10](#10-silver-table-catalog)).

```mermaid
---
config:
  theme: base
  htmlLabels: false
  themeVariables:
    primaryColor: "#163D33"
    primaryTextColor: "#F7FEFB"
    primaryBorderColor: "#607D75"
    nodeTextColor: "#F7FEFB"
    textColor: "#F7FEFB"
    lineColor: "#607D75"
    tertiaryColor: "#213931"
    edgeLabelBackground: "#213931"
    rowOdd: "#172C26"
    rowEven: "#223B33"
    attributeBackgroundColorOdd: "#172C26"
    attributeBackgroundColorEven: "#223B33"
---
erDiagram
    CESTUJICI["silver.cestujici"] {
        string passenger_key PK
    }
    REVIZOR["silver.revizor"] {
        string inspector_key PK
        date valid_from
        date valid_to
    }
    KONTROLA["silver.prepravni_kontrola"] {
        bigint inspection_case_sk PK
        string passenger_key FK
        string inspector_key FK
        string line_code FK
        string transport_mode FK
        string stop_key_type FK
        string stop_key FK
        string stop_context FK
        timestamp inspected_at
    }
    POHLEDAVKA["silver.pohledavka"] {
        bigint receivable_sk PK
        bigint inspection_case_sk FK
    }
    PLATBA["silver.platba"] {
        bigint payment_sk PK
        bigint receivable_sk FK
        timestamp payment_at
    }
    KROK_VYMAHANI["silver.collection_vymahani"] {
        bigint collection_action_sk PK
        bigint receivable_sk FK
        date action_date
    }
    REKLAMACE["silver.claim_reklamace_pokuty"] {
        bigint claim_sk PK
        bigint inspection_case_sk FK
    }
    VRATKA["silver.refund"] {
        bigint refund_sk PK
        bigint claim_sk FK
        bigint payment_sk FK
    }
    UCET["silver.app_user"] {
        string app_user_key PK
        timestamp registered_at
    }
    MAPA_IDENTITY["silver.map_app_user_to_passenger"] {
        string app_user_key PK, FK
        string passenger_key FK
        string match_method
        string match_status
    }
    VERZE_PROFILU["silver.app_user_hist"] {
        string app_user_key PK, FK
        timestamp _valid_from PK
        timestamp _valid_to
    }
    RELACE["silver.app_session"] {
        string session_id PK
        string app_user_key FK
        string campaign_id FK
        timestamp session_start_at
    }
    UDALOST["silver.app_event"] {
        string event_id PK
        string session_id FK
        string ticket_sale_id FK
        timestamp event_at
    }
    PRODEJ["silver.ticket_sale"] {
        string ticket_sale_id PK
        string line_code FK
        string transport_mode FK
        string stop_key_type FK
        string stop_key FK
        string stop_context FK
        timestamp sale_at
        int validity_minutes
    }
    STAV_PRODEJE["silver.ticket_sale_status_observation"] {
        string ticket_sale_id PK, FK
        string batch_id PK
        string transaction_status
        timestamp observed_at
    }
    KAMPAN["silver.app_campaign"] {
        string campaign_id PK
    }
    LINKA["silver.ref_line"] {
        string line_code PK
        string transport_mode PK
    }
    MAPA_LINKY_GTFS["silver.map_internal_line_to_gtfs_route"] {
        string line_code PK, FK
        string transport_mode PK, FK
        date snapshot_date PK
        string route_id FK
        timestamp route_valid_from FK
        string match_status
    }
    LINKA_GTFS["silver.gtfs_route_hist"] {
        string route_id PK
        timestamp _valid_from PK
        timestamp _valid_to
    }
    MAPA_ZASTAVKY_PID["silver.map_internal_stop_to_pid_node"] {
        string stop_key_type PK
        string stop_key PK
        string stop_context PK
        string node_id FK
        string match_status
    }
    UZEL_PID["silver.pid_stop_group"] {
        string node_id PK
    }
    NASTUPISTE_PID["silver.pid_stop"] {
        string pid_stop_id PK
        string node_id FK
    }
    VAZBA_PID_GTFS["silver.map_pid_stop_to_gtfs_stop"] {
        string pid_stop_id PK, FK
        string gtfs_stop_id PK, FK
        timestamp stop_valid_from FK
    }
    ZASTAVKA_GTFS["silver.gtfs_stop_hist"] {
        string stop_id PK
        timestamp _valid_from PK
        timestamp _valid_to
    }
    PODNET["silver.podnet_cestujiciho"] {
        bigint submission_sk PK
        string line_code FK
        string transport_mode FK
        string stop_key_type FK
        string stop_key FK
        string stop_context FK
    }

    CESTUJICI o|..o{ KONTROLA : identita
    REVIZOR o|..o{ KONTROLA : proveruje
    KONTROLA ||..o{ POHLEDAVKA : vznik
    POHLEDAVKA ||..o{ PLATBA : uhrada
    POHLEDAVKA ||..o{ KROK_VYMAHANI : vymahani
    KONTROLA ||..o{ REKLAMACE : spor
    REKLAMACE ||..o{ VRATKA : vysledek
    PLATBA ||..o{ VRATKA : puvodni_uhrada
    CESTUJICI o|..o{ MAPA_IDENTITY : shoda
    UCET ||--|| MAPA_IDENTITY : vyhodnoceni
    UCET ||--o{ VERZE_PROFILU : historie
    UCET o|..o{ RELACE : aktivita
    KAMPAN o|..o{ RELACE : zdroj_relace
    RELACE ||..o{ UDALOST : obsahuje
    PRODEJ o|..o{ UDALOST : odkaz
    PRODEJ ||--o{ STAV_PRODEJE : pozorovani
    LINKA o|..o{ KONTROLA : lokace
    LINKA o|..o{ PRODEJ : lokace
    LINKA o|..o{ PODNET : lokace
    LINKA ||--o{ MAPA_LINKY_GTFS : preklad
    LINKA_GTFS o|..o{ MAPA_LINKY_GTFS : vybrana_verze
    MAPA_ZASTAVKY_PID o|..o{ KONTROLA : vstup_lokace
    MAPA_ZASTAVKY_PID o|..o{ PRODEJ : vstup_lokace
    MAPA_ZASTAVKY_PID o|..o{ PODNET : vstup_lokace
    UZEL_PID o|..o{ MAPA_ZASTAVKY_PID : potvrzeny_uzel
    UZEL_PID ||..o{ NASTUPISTE_PID : obsahuje
    NASTUPISTE_PID ||--o{ VAZBA_PID_GTFS : preklad
    ZASTAVKA_GTFS o|..o{ VAZBA_PID_GTFS : vybrana_verze
```

| Propojení | Podmínka spojení |
| --- | --- |
| Kontrola ↔ aplikace a prodej | `passenger_key` → potvrzená mapa účtů → `app_user_key` v relaci → `session_id` v události → `ticket_sale_id`. Kandidáty vyhodnotit na zrnu kontroly. Reklamaci připojit samostatně přes `inspection_case_sk`. |
| Kontrola, prodej a podnět ↔ linka | Spojit celé `(line_code, transport_mode)`. Pro GTFS vybrat mapu k datu referenčního snímku a potvrzenou verzi `(route_id, route_valid_from)`. Začátek platnosti verze může předcházet datu snímku. |
| Kontrola, prodej a podnět ↔ uzel | Spojit celé `(stop_key_type, stop_key, stop_context)`. `stop_context` představuje rozlišující kontext obce nebo linky. Pro jednoznačný vstup bez dalšího kontextu se použije hodnota `bez_upresneni`. Do prostorových výpočtů vstupuje pouze potvrzený `node_id`. |
| Uzel PID ↔ zastávka GTFS | Přechod přes nástupiště PID a jeho dvojice s GTFS ze snímku použitého pro seznam PID. Vazba může vrátit více nástupišť, výsledky na úrovni uzlu se proto agregují po `node_id`. |
| Prodej ↔ počasí, událost ↔ svátek | Časová obohacení z katalogu. Počasí přes UTC hodinu a určený měřicí bod, svátek přes místní datum. |

### 9.3 Identita cestujícího a účet

- **Cestující.** `passenger_key` je HMAC-SHA256 ze stabilního `CESTUJICI.PERSON_SK`. Stejný vstup poskytuje `PREPRAVNI_KONTROLA.PERSON_ID`, který na `PERSON_SK` odkazuje ve [fyzickém schématu](https://github.com/leonidfilippov/dpp-silver-standard/blob/f1657f86553d1a276e4af87f96d6729cf4a1b9ef/Podklady%20a%20materialy/source_database_schema.md#deklarované-cizí-klíče). Záznamy osob s různými `PERSON_SK` zůstávají samostatné, dokud není doložena duplicita.
- **Účet.** `app_user_key` je HMAC-SHA256 z `APP_USER_ID` shodně pro `APP_USER` a `APP_SESSION`. Účet má stálý klíč a samostatné verze profilu. Prodej z aplikace se účtu přiřazuje přes `APP_EVENT.TICKET_SALE_ID → SESSION_ID → APP_SESSION.APP_USER_ID`. Přiřazení používá přednostně událost `PURCHASE_COMPLETED`. Jinou událost lze využít při jediné doložené shodě účtu. Konflikt účtů se vykáže jako nejednoznačný a prodej se osobě nepřiřadí.
- **Párování.** Nad Bronze se zkusí shoda `PERSON_CRM_ID`. Pokud CRM ID účtu chybí, použije se úplná a jednoznačná shoda normalizovaného jména, příjmení a data narození. Jména se sjednotí ve velikosti písmen, diakritice a mezerách, zástupná data narození se vynechají. Mapa má jeden výsledek na účet a obsahuje klíče, metodu a stav `matched`, `ambiguous` nebo `unmatched`. Pouze `matched` má vyplněný `passenger_key`. Více účtů jedné osoby je platná vazba. Profilace doložila 10 746 shod přes CRM ID, ale v tehdejším snímku mělo účet jen 397 ze 4 220 kontrolovaných osob. Pokrytí se přepočítá z použitých dávek.
- **Reprodukovatelnost HMAC.** Všechny transformace v jednom squadu používají stejný stabilní tajný klíč. Vstupem je UTF-8 bez BOM z `json.dumps(["v1", domain, value], ensure_ascii=False, separators=(",", ":"))`, například `["v1","passenger","12345"]`. Další domény jsou `app_user` a `inspector`. `PERSON_SK` a `INSPECTOR_SK` se serializují jako desetinné celé číslo bez úvodních nul. Textové `APP_USER_ID` se v obou tabulkách zpracuje shodně, s ořezem pomocí Python `str.strip()` a zachováním velikosti písmen. Před nasazením se ověří, že normalizace neslučuje různé účty. Výstup je 64 malých hexadecimálních znaků. Chybějící nebo neplatný vstup znamená chybějící klíč a DQ nález. Při změně klíče či formátu se společně přepočítají entity i vazby z Bronze.

### 9.4 Lokace a čas

- **Linka.** Společný klíč tvoří normalizované číslo linky a druh dopravy. Číselné linky se sjednotí odstraněním úvodních nul. Chybějící druh lze doplnit z reference pouze při jednoznačné shodě. Překlad na GTFS používá číslo linky a druh dopravy. `route_id` zůstává identifikátorem GTFS. Linka 119 byla v profilovaném snímku bez shody v GTFS.
- **Zastávka.** Kontroly vstupují do mapy přes `STATION_STOP_NAME`, prodeje a podněty přes interní `STOP_ID`. Pro kód lze použít název `STOP_REPORTED` z podnětu se stavem `EXACT_MATCH`. Výstupem je `node_id` uzlu PID. Více shod může rozlišit doložený kontext obce nebo linky. Profilace doložila název pro 109 ze 130 kódů, přiřazení uzlu čeká na ověření. Prodeje bez lokace mají vlastní skupinu pro výsledky na úrovni sítě.
- **Historizace.** GTFS a profil účtu používají nepřekrývající se intervaly `[_valid_from, _valid_to)`. Časová vazba spojí klíč entity s jedinou verzí, která začala nejpozději při události a končí až po ní nebo je stále otevřená (`_valid_to IS NULL`). Mapování GTFS vychází ze stejného snímku jako cílové entity. Druhý úplný snímek umožní uzavřít zaniklé verze i vazby a ověřit stabilitu klíčů. Pro události před prvním snímkem se případné přiřazení první verze označí jako aproximace. Změny profilu účtu jsou doložené od pozorování ve snímku. Seznam PID se nehistorizuje, používá se nejnovější úplný snímek. Historie Fabric SQL vychází z datovaných událostí a stavů k datu snímku.
- **Časy.** Okamžiky se srovnávají v UTC, lhůty a denní souhrny podle pražského kalendáře. Původní čas zůstává dohledatelný. Při neověřené zóně Azure SQL se hodinové a mezisystémové výsledky označí jako neověřené. Počasí se připojí přes UTC hodinu a určený měřicí bod. Svátky přes místní datum.

## 10. Silver Table Catalog

Názvy tabulek se řídí [kap. 2](#2-pojmenování). U tabulek převzatých ze zdroje se zachovává název entity malými písmeny.

**Jak číst sloupec Rozsah**

- **C (core)** — tabulka potřebná pro některou ze základních otázek 1, 5, 6, 8 a 11 nebo pro společné kontroly kvality dat.
- **O (optional)** — tabulka pro volitelnou otázku nebo doplňující pohled na základní data.
- **H (SCD2)** — doplňkový příznak k **C** nebo **O**. Verze má interval `[_valid_from, _valid_to)` a příznak `_is_current`. Při změně se uzavře předchozí verze (`_is_current = false`) a vznikne nová s `_valid_to IS NULL` a `_is_current = true`. [Pravidla historizace](#6-historizace)

Například `silver.prepravni_kontrola` má **C**, `silver.gtfs_route_hist` má **C, H** a `silver.app_user_hist` má **O, H**.

Sloupec *Vazba nebo specifická kontrola* shrnuje hlavní kontroly. Úplný seznam pravidel s kódy, závažností a reakcí je v [registru pravidel DQ](#11-registr-pravidel-dq).

| Název tabulky | Popis | Zrno a klíč | Vstup z Bronze nebo odvození | Vazba nebo specifická kontrola | Rozsah |
| --- | --- | --- | --- | --- | --- |
| `meta.dq_issue` | Nález pravidla na konkrétním záznamu. | Nález · běh + pravidlo + tabulka + klíč a verze řádku | Výstup kontrol DQ | Odkaz na dávku nebo karanténu. Pro Q14 sloučit opakované nálezy na stejném řádku. | O |
| `meta.dq_results` | Souhrn průběhu a výsledků kontrol kvality. | Výsledek · běh + tabulka + pravidlo | Výstup kontrol DQ | Počet vyhodnocených řádků a selhání. | C |
| `meta.dq_rule` | Registr pravidel kvality dat a jejich reakcí. | Pravidlo · rule_id + target_table | Konfigurace DQ | Každé pravidlo má jednoznačný kód, podmínku, závažnost, reakci a odpovědnou doménu. | C |
| `silver.app_campaign` | Kampaň nebo notifikace v aplikaci. | Kampaň · campaign_id | APP_CAMPAIGN | Ověřit čas a nezáporný počet odeslání. Rozlišit neodeslané kampaně. | O |
| `silver.app_event` | Událost v mobilní aplikaci. | Událost · event_id | APP_EVENT | Vazba na relaci a případný prodej. Ověřit typ a časovou posloupnost. | C |
| `silver.app_session` | Jedna návštěva uživatele v aplikaci. | Relace · session_id | APP_SESSION | Vazba na účet a případnou kampaň. Označit osiřelé relace a konec před začátkem. | C |
| `silver.app_store_review` | Hodnocení aplikace v obchodě. | Recenze · review_id | APP_STORE_REVIEW | Verze aplikace a obchod. Hodnocení 1–5. | O |
| `silver.app_user` | Pseudonymizovaný účet aplikace. | Pozorovaný účet · app_user_key | APP_USER | Ověřit čas registrace a jeho konzistenci mezi dávkami. | C |
| `silver.app_user_hist` | Pozorované změny profilu účtu. | Verze profilu · app_user_key + _valid_from | Dvě plné dávky APP_USER | Vazba na účet. Ověřit nepřekryv a jedinou aktuální verzi. | O, H |
| `silver.cestujici` | Pseudonymizovaný záznam cestujícího. | Záznam osoby · passenger_key z PERSON_SK | CESTUJICI | Pseudonym je unikátní. Datum narození zobecnit na rok a podezření na duplicitní osobu evidovat v DQ. | C |
| `silver.claim_reklamace_pokuty` | Reklamace přirážky a její výsledek. | Reklamace · claim_sk, business ID claim_id | CLAIM_REKLAMACE_POKUTY | Vazba na kontrolu. Ověřit soulad stavu, výsledku a času vyřízení. | C |
| `silver.collection_vymahani` | Datovaný krok vymáhání pohledávky. | Krok · collection_action_sk, business ID collection_action_id | COLLECTION_VYMAHANI | Vazba na pohledávku. Ověřit pořadí a kombinaci typu kroku a stavu. | C |
| `silver.csu_obyvatelstvo` | Roční počet obyvatel městské části. | Roční údaj · city_district_code + rok | ČSÚ obyvatelstvo | Vazba na městskou část. Použít jeden součet nebo úplné nepřekrývající se skupiny. | O |
| `silver.csu_ubytovani_turismus` | Statistika hostů a přenocování podle území a rezidence. | Údaj · ukazatel + období + území + rezidence | ČSÚ ubytování | Bronze obsahuje všechna území, vybrat Prahu. Ověřit časové zrno a rozlišení součtu od rezidentů a nerezidentů. | O |
| `silver.gtfs_agency_hist` | Verze organizátora dopravy z GTFS. | Verze organizátora · agency_id + _valid_from | GTFS agency | Kontrolovat nepřekryv a platnost vůči příslušnému snímku. | O, H |
| `silver.gtfs_route_hist` | Verze linky podle snímků jízdních řádů. | Verze linky · route_id + _valid_from | GTFS routes | Vazba na organizátora. Kontrolovat hranice platnosti a nepřekryv verzí. | C, H |
| `silver.gtfs_route_sub_agency_hist` | Časová vazba GTFS linky na skutečného dopravce. | Verze dvojice · route_id + sub_agency_id + _valid_from | GTFS route_sub_agencies | Vazba M:N. Ověřit oba konce ve stejném snímku. | O, H |
| `silver.gtfs_stop_hist` | Verze zastávky nebo nástupiště GTFS. | Verze zastávky · stop_id + _valid_from | GTFS stops | Kontrolovat souřadnice a nepřekryv verzí. | C, H |
| `silver.gtfs_sub_agency_hist` | Verze skutečného dopravce z rozšíření GTFS. | Verze dopravce · sub_agency_id + _valid_from | GTFS route_sub_agencies | Ověřit jednoznačnost identifikátoru dopravce ve snímku. | O, H |
| `silver.map_app_user_to_passenger` | Výsledek párování účtu aplikace s cestujícím. | Vyhodnocený účet · app_user_key | APP_USER, CESTUJICI | Vazba na účet a potvrzenou osobu. Evidovat nepárované i nejednoznačné účty. | C |
| `silver.map_internal_line_to_gtfs_route` | Přiřazení referenční linky k verzi linky GTFS. | Výsledek ve snímku · line_code + transport_mode + snapshot_date | Interní linky, GTFS routes | Nejvýše jedna potvrzená verze GTFS ve snímku. | C |
| `silver.map_internal_stop_to_pid_node` | Přiřazení interního identifikátoru zastávky k uzlu PID. | Vyhodnocený vstup · stop_key_type + stop_key + stop_context | PREPRAVNI_KONTROLA, TICKET_SALE, PODNET_CESTUJICIHO, seznam PID | Do prostorové agregace vstupuje pouze potvrzený node_id. | C |
| `silver.map_pid_stop_group_to_city_district` | Přiřazení uzlu PID k městské části. | Vyhodnocený uzel · node_id | Seznam PID, hranice MČ (GeoJSON) | Bod v polygonu. Hranici nebo více kandidátů označit jako nejednoznačné. | O |
| `silver.map_pid_stop_to_gtfs_stop` | Vazba nástupiště PID na zastávku GTFS v referenčním snímku. | Dvojice · pid_stop_id + gtfs_stop_id | Seznam zastávek PID, GTFS stops | Ověřit obě strany vůči referenčnímu snímku. | C |
| `silver.openmeteo_weather` | Hodinové pozorování počasí pro určený bod. | Hodina v bodě · weather_at + latitude + longitude | Open-Meteo | Ověřit zónu požadavku, duplicity a mezery hodin. | O |
| `silver.pid_stop` | Nástupiště ze seznamu PID. | Nástupiště · pid_stop_id | Seznam zastávek PID | Nástupiště patří uzlu. Ověřit souřadnice a unikátnost klíče. | C |
| `silver.pid_stop_group` | Uzel sdružující nástupiště PID. | Uzel · node_id | Seznam zastávek PID | Referenční úroveň pro prostorové spojení kontrol a prodejů. | C |
| `silver.pid_stop_line` | Vazba nástupiště na obsluhující linku. | Dvojice · pid_stop_id + line_code + transport_mode | Seznam zastávek PID | Více linek na nástupiště je přípustných. Použít úplný klíč linky. | O |
| `silver.pid_stop_zone` | Vazba nástupiště na tarifní pásmo. | Dvojice · pid_stop_id + zone_code | Seznam zastávek PID | Více pásem na nástupiště je přípustných. | O |
| `silver.platba` | Úhrada pohledávky nebo pokus o úhradu. | Pokus · payment_sk, business ID payment_id | PLATBA | Vazba na pohledávku. Ověřit stav, částku a čas platby na místě proti kontrole. | C |
| `silver.podnet_cestujiciho` | Podnět cestujícího včetně tématu a vyřízení. | Podnět · submission_sk, business ID submission_id | PODNET_CESTUJICIHO | Vazba na linku, uzel a téma. Rozlišit čas incidentu, podání a vyřízení. | O |
| `silver.pohledavka` | Předepsaná přirážka a stav dluhu. | Pohledávka · receivable_sk, business ID receivable_id | POHLEDAVKA | Vazba na kontrolu. Ověřit splatnost a zůstatek s ohledem na rozhodnuté reklamace. | C |
| `silver.prepravni_kontrola` | Případ přepravní kontroly. | Případ · inspection_case_sk, business ID case_id | PREPRAVNI_KONTROLA | Vazba na cestujícího, revizora, linku a mapu uzlu. Ověřit složení data a času. | C |
| `silver.quarantine_<tabulka>` | Vyřazené řádky jedné cílové tabulky ve schématu `silver`. Příklad `silver.quarantine_platba` pro `silver.platba`. | Vyřazený řádek a jeho verze × běh | Vyřazené vstupní záznamy | Zachovat odkaz na zdroj a důvody pro opakované zpracování. Přístup omezit po tabulkách podle [kap. 5](#5-kvalita-dat-a-karanténa). | C |
| `silver.ref_app_event_type` | Číselník typů událostí aplikace. | Hodnota · code | APP_EVENT | Rozlišit nákup, aktivaci a ostatní události. | C |
| `silver.ref_campaign_target` | Číselník cílových skupin kampaní. | Hodnota · code | APP_CAMPAIGN | Sjednotit význam cílení kampaně. | O |
| `silver.ref_campaign_type` | Číselník druhů kampaní a oznámení. | Hodnota · code | APP_CAMPAIGN | Rozlišit kampaně s odesíláním a ostatní. | O |
| `silver.ref_city_district` | Referenční seznam městských částí Prahy. | Městská část · district_code | Hranice MČ (GeoJSON) | Ověřit unikátnost kódů a platnost geometrie. | O |
| `silver.ref_claim_reason` | Číselník důvodů podání reklamace. | Hodnota · code | CLAIM_REKLAMACE_POKUTY.CLAIM_REASON | Ověřit jednoznačný převod důvodu. | C |
| `silver.ref_claim_resolution` | Číselník výsledků reklamace. | Hodnota · code | CLAIM_REKLAMACE_POKUTY.RESOLUTION | Rozlišit plné uznání, částečné uznání a ostatní výsledky. | C |
| `silver.ref_claim_status` | Číselník stavů reklamace. | Hodnota · code | CLAIM_REKLAMACE_POKUTY.CLAIM_STATUS | Rozlišit probíhající a ukončené reklamace. | C |
| `silver.ref_collection_action_status` | Číselník stavů jednotlivých kroků vymáhání. | Hodnota · code | COLLECTION_VYMAHANI.STATUS | Konečnost vyhodnocovat v kombinaci s typem kroku po potvrzení významu. | C |
| `silver.ref_collection_action_type` | Číselník kroků vymáhání. | Hodnota · code | COLLECTION_VYMAHANI.ACTION_TYPE | Uchovat pořadí kroků. | C |
| `silver.ref_country` | Číselník zemí registrace cestujících. | Hodnota · code | CESTUJICI.PERSON_REGISTRATION | Označit neznámé nebo nestandardní hodnoty. | O |
| `silver.ref_csu_indicator` | Číselník statistických ukazatelů a jejich jednotek. | Ukazatel · code | ČSÚ ubytování | Ověřit, že kód jednoznačně určuje význam a jednotku. | O |
| `silver.ref_holiday` | Referenční kalendář českých státních svátků. | Svátek · holiday_date | Nager.Date | Ověřit pokrytí všech analyzovaných let. | O |
| `silver.ref_line` | Referenční seznam interních a síťových linek. | Linka · line_code + transport_mode | Interní lokace, GTFS, seznam PID | Ověřit kolize normalizovaných kódů ve stejném druhu dopravy. | C |
| `silver.ref_os` | Číselník operačních systémů v aplikaci. | Hodnota · code | APP_SESSION, APP_USER | Sjednotit zdrojové hodnoty systémů. | O |
| `silver.ref_passenger_category` | Číselník tarifních kategorií cestujících. | Hodnota · code | TICKET_SALE | Ověřit známou tarifní kategorii. | O |
| `silver.ref_payment_channel` | Číselník kanálů úhrady pohledávky. | Hodnota · code | PLATBA.PAYMENT_CHANNEL | Ověřit jednoznačné mapování kanálu. | C |
| `silver.ref_payment_method` | Sdílený číselník způsobů úhrady pohledávek a jízdenek. | Hodnota · code | PLATBA, TICKET_SALE | Sjednotit hodnoty z obou zdrojů. | C |
| `silver.ref_payment_status` | Číselník stavů pokusů o úhradu pohledávky. | Hodnota · code | PLATBA.PAYMENT_STATUS | Rozlišit úspěšné a neúspěšné úhrady. | C |
| `silver.ref_receivable_status` | Číselník stavů pohledávky. | Hodnota · code | POHLEDAVKA.STATUS | Rozlišit otevřené, uhrazené a zrušené pohledávky. | C |
| `silver.ref_refund_status` | Číselník stavů pokusů o vrácení peněz. | Hodnota · code | REFUND | Rozlišit dokončenou a selhanou vratku. | C |
| `silver.ref_resolution_type` | Číselník způsobů vyřízení podnětu. | Hodnota · code | PODNET_CESTUJICIHO.RESOLUTION_TYPE | Ověřit přípustný způsob vyřízení. | O |
| `silver.ref_sale_status` | Číselník stavů prodeje jízdenky. | Hodnota · code | TICKET_SALE.TRANSACTION_STATUS | Rozlišit úspěšný prodej, storno a vrácení. | C |
| `silver.ref_sales_channel` | Číselník prodejních kanálů jízdenek. | Hodnota · code | TICKET_SALE | Rozlišit aplikaci, automat, terminál a další kanály. | C |
| `silver.ref_stop_match_status` | Číselník stavů přiřazení zastávky u podnětu. | Hodnota · code | PODNET_CESTUJICIHO.STOP_MATCH_STATUS | Pro mapování z podnětů použít jen doložené přesné shody. | O |
| `silver.ref_store` | Číselník obchodů s aplikacemi. | Hodnota · code | APP_STORE_REVIEW | Ověřit případnou vazbu obchodu na operační systém. | O |
| `silver.ref_submission_category` | Číselník hlavních témat podnětů. | Hodnota · code | PODNET_CESTUJICIHO.CATEGORY | Ověřit přípustnou kategorii. | O |
| `silver.ref_submission_channel` | Číselník kanálů podání podnětu. | Hodnota · code | PODNET_CESTUJICIHO.SUBMISSION_CHANNEL | Ověřit přípustný kanál. | O |
| `silver.ref_submission_status` | Číselník stavů vyřízení podnětu. | Hodnota · code | PODNET_CESTUJICIHO.STATUS | Rozlišit otevřené a uzavřené případy. | O |
| `silver.ref_submission_subcategory` | Číselník podrobných témat podnětů. | Hodnota · code | PODNET_CESTUJICIHO.SUBCATEGORY | Ověřit příslušnost podkategorie ke kategorii. | O |
| `silver.ref_submission_type` | Číselník typů podnětů. | Hodnota · code | PODNET_CESTUJICIHO.SUBMISSION_TYPE | Rozlišit stížnost, návrh a ostatní typy. | O |
| `silver.ref_tariff_zone` | Číselník tarifních pásem PID. | Hodnota · code | Seznam zastávek PID | Ověřit přípustné kódy pásem. | O |
| `silver.ref_ticket_type` | Číselník typů jízdenky a doložených vlastností typu. | Hodnota · code | TICKET_SALE | Délku platnosti převzít z typu pouze při doložené závislosti. | C |
| `silver.ref_transport_mode` | Sdílený číselník druhů dopravy. | Hodnota · code | PREPRAVNI_KONTROLA, PODNET_CESTUJICIHO, GTFS routes | Sjednotit interní názvy a kódy GTFS. | C |
| `silver.ref_weather_code` | Číselník kódů meteorologických podmínek. | Hodnota · code | Open-Meteo | Ověřit přípustný kód WMO. | O |
| `silver.refund` | Pokus o vrácení peněz po reklamaci. | Pokus · refund_sk, business ID refund_id | REFUND | Vazba na reklamaci a původní platbu. Ověřit shodný případ. | C |
| `silver.revizor` | Pseudonymizovaný revizor s doloženým obdobím oprávnění. | Revizor · inspector_key z INSPECTOR_SK | REVIZOR | Převzít období ze zdroje, ověřit hranice a kontroly mimo platnost. | O |
| `silver.ticket_sale` | Deduplikovaný prodej jízdenky. | Prodej · ticket_sale_id | TICKET_SALE | Typ, kanál, způsob platby a doložená platnost z VALIDITY_MINUTES. Lokace přes mapy a účet přes relaci a událost. | C |
| `silver.ticket_sale_status_observation` | Pozorovaný stav prodeje v konkrétní dávce. | Pozorování · ticket_sale_id + batch_id | Verze TICKET_SALE | Jeden deterministicky vybraný stav za dávku. Uchovat čas pozorování a UPDATED_AT. | C |

Prodej zůstává jeden na `TICKET_SALE_ID` i při opětovném zaslání s novým technickým ID. Změny řadíme podle `UPDATED_AT` a času ingestu. Při shodě použijeme dokumentované pořadí stavů a hash obsahu a zaznamenáme konflikt. Pro dobu zápisu se samostatně uchová **první pozorované** `CREATED_AT`. Čas pozorování stavu ve snímku i `UPDATED_AT` mají vlastní význam. Datum storna vyžaduje doloženou událost.

Každá tabulka kontroluje unikátnost klíče a povinné hodnoty. Chybějící klíč nebo nepřevoditelná povinná hodnota vedou ke karanténě. Osiřelý odkaz, neznámý číselník a nejednoznačné mapování dávají varování. Překryv verzí blokuje použití dotčené vazby do opravy. U podezřelé ceny se eviduje DQ nález a zdrojová hodnota. Automatický přepočet vyžaduje doloženou jednotku a jednoznačné pravidlo. Změnu dluhu doloženou uznanou reklamací zohlední pravidlo pro kontrolu zůstatku.

## 11. Registr pravidel DQ

Registr pravidel pro `meta.dq_rule`. Každé pravidlo má kód v `snake_case`, cílovou tabulku, podmínku, závažnost, reakci a odpovědnou doménu podle [§ 5.1](#51-povinné-kontroly-kvality). Kontroly, které potřebují původní osobní hodnoty (datum narození, volný text), běží nad Bronze s omezeným přístupem ještě před pseudonymizací.

### 11.1 Závažnost a reakce

| Závažnost | Co se stane | Kam se zapíše |
| --- | --- | --- |
| `quarantine` | Řádek nejde do Silver. | `silver.quarantine_<tabulka>` s kódem pravidla, `run_id` a odkazem na zdroj. |
| `warning` | Řádek zůstane v Silver. Nepoužitelná nepovinná hodnota je `NULL`. | Kód pravidla v `_dq_issues` (víc kódů oddělených `;`) a souhrn v `meta.dq_results`. |
| `block` | Zápis dotčené tabulky se zastaví. Běh skončí `FAILED` a pipeline pošle upozornění. Bronze se načítá dál. | `meta.run_log` a `meta.dq_results`. |

Každé vyhodnocení se zapíše do `meta.dq_results` (běh × tabulka × pravidlo, počet kontrolovaných a selhaných řádků). Nález na konkrétním řádku se zapíše do `meta.dq_issue` jako podklad pro otázku 14.

**Domény:** S1 kontroly a finance · S2 aplikace a prodej · S3 doprava a kontext · S4 business definice · SG společné (vedení guildy).

Prahy označené *(k ověření)* jsou pracovní. Potvrdí se po profilování Bronze a zapíší do `meta.dq_rule`.

### 11.2 Společná pravidla pro všechny tabulky

| `rule_id` | Podmínka | Závažnost | Reakce | Doména |
| --- | --- | --- | --- | --- |
| `pk_missing` | Klíč tabulky podle katalogu je `NULL` nebo prázdný. | `quarantine` | Řádek do karantény. | SG |
| `key_not_unique` | Po deduplikaci zůstává víc řádků se stejným klíčem. | `block` | Zastavit zápis tabulky, opravit deduplikaci. | SG |
| `dup_tiebreak` | Mezi rozdílnými řádky se stejným klíčem rozhodlo pomocné kritérium ([§ 4.3](#43-deduplikace-a-zápis)). | `warning` | Ponechat vybraný řádek, ostatní evidovat k revizi. | SG |
| `required_null` | Povinný sloupec podle katalogu je `NULL`. | `quarantine` | Řádek do karantény. | SG |
| `type_cast_failed` | Povinnou hodnotu nelze převést na cílový typ (např. text místo částky). | `quarantine` | Řádek do karantény. | SG |
| `type_cast_optional` | Nepovinnou hodnotu nelze převést na cílový typ. | `warning` | Hodnota `NULL`, původní hodnota podle klasifikace. | SG |
| `orphan_fk` | Cizí klíč odkazuje na neexistující nadřazený záznam (sirotek). | `warning` | Řádek zůstane, výpočty používají jen potvrzené vazby. | SG |
| `ref_unknown` | Hodnota není v příslušném číselníku `silver.ref_*`. | `warning` | Kód `NULL`, původní hodnota v `_raw`. | SG |
| `bool_unknown` | Boolean mimo `A`, `Y`, `1`, `true`, `N`, `0`, `false`. | `warning` | Hodnota `NULL`. | SG |
| `future_timestamp` | Okamžik události je pozdější než `_ingested_at` dávky. Neplatí pro sloupce, které budoucí být mohou (splatnost, konec platnosti). | `warning` | U nepovinného sloupce `NULL`. | SG |
| `dst_nonexistent_hour` | Místní čas spadá do neexistující hodiny při přechodu na letní čas. | `warning` | Převod podle [§ 3.3](#33-změna-letního-a-zimního-času). | SG |
| `dst_repeated_hour` | Místní čas spadá do opakované hodiny při přechodu na zimní čas. | `warning` | Převod podle [§ 3.3](#33-změna-letního-a-zimního-času). | SG |
| `key_incomplete` | Chybí vstup pro technický klíč nebo pseudonym (HMAC). | `warning` | Klíč `NULL`. | SG |
| `volume_anomaly` | Počet řádků dávky je mimo očekávaný rozsah *(práh k ověření, např. pod 50 % mediánu předchozích dávek)*. | `block` | Zastavit zápis tabulky, upozornění z pipeline. | SG |
| `pii_in_log` | Hodnota z osobního sloupce by se zapsala do logu, chybové zprávy nebo `_dq_issues`. | `block` | Zastavit běh. Logy obsahují jen kódy, počty a technické klíče. | SG |

#### Pravidla pro tabulky SCD2 (`_hist`)

| `rule_id` | Podmínka | Závažnost | Reakce | Doména |
| --- | --- | --- | --- | --- |
| `hist_overlap` | Intervaly `[_valid_from, _valid_to)` jedné identity se překrývají. | `block` | Pozastavit časové vazby na tabulku do opravy intervalů. | SG |
| `hist_multiple_current` | Jedna identita má víc otevřených verzí (`_valid_to IS NULL`). | `block` | Jako `hist_overlap`. | SG |
| `hist_nonpositive_interval` | Uzavřený interval má `_valid_to <= _valid_from`. | `block` | Jako `hist_overlap`. | SG |
| `hist_current_flag_mismatch` | `_is_current` neodpovídá `_valid_to IS NULL`. | `block` | Přepočítat příznak. | SG |

#### Pravidla pro číselníky (`ref_*`) a mapy (`map_*`)

| `rule_id` | Podmínka | Závažnost | Reakce | Doména |
| --- | --- | --- | --- | --- |
| `ref_code_duplicate` | Kód číselníku není unikátní. | `block` | Zastavit zápis číselníku. | SG |
| `ref_description_missing` | Kód nemá popis. | `warning` | Doplnit popis. | SG |
| `map_multiple_results` | Na jedno zrno mapy připadá víc než jeden výsledek. | `block` | Zastavit zápis mapy. | SG |
| `map_ambiguous` | Vstup má víc kandidátů na shodu (`match_status = ambiguous`). | `warning` | Cíl `NULL`, do analytického JOIN nevstupuje. | SG |
| `map_unmatched` | Vstup nemá kandidáta (`match_status = unmatched`). | `warning` | Cíl `NULL`, vykázat pokrytí mapy. | SG |
| `map_coverage_low` | Podíl potvrzených shod je pod prahem *(k ověření, např. 80 %)*. | `warning` | Upozornit doménu, výsledky dotčených otázek označit jako neúplné. | SG |

### 11.3 Kontroly a finance (S1)

#### `silver.cestujici`

Kontroly data narození běží nad Bronze, protože Silver ukládá jen rok narození.

| `rule_id` | Podmínka | Závažnost | Reakce |
| --- | --- | --- | --- |
| `birthdate_out_of_range` | `PERSON_BIRTHDATE` je v budoucnosti nebo před `1900-01-01`. | `warning` | `birth_year = NULL`. |
| `birthdate_implausible` | Věk k datu běhu je nad 110 let. Profilování našlo 1 082 osob narozených do roku 1915. | `warning` | Hodnota se nemění, osoba se ve věkových analýzách vykáže zvlášť. |
| `person_duplicate_suspect` | Různé `PERSON_SK` mají stejné normalizované jméno, příjmení a datum narození. | `warning` | Neslučovat, evidovat jako podklad pro otázku 14. |
| `crm_id_not_unique` | `PERSON_CRM_ID` se opakuje u různých `PERSON_SK`. | `warning` | Párování přes CRM ID pro dotčené osoby označit `ambiguous`. |
| `registration_country_invalid` | `PERSON_REGISTRATION` není platný dvoupísmenný kód země. | `warning` | Kód `NULL` (`ref_unknown`). |

#### `silver.revizor`

| `rule_id` | Podmínka | Závažnost | Reakce |
| --- | --- | --- | --- |
| `inspector_validity_inverted` | `VALID_TO < VALID_FROM`. | `warning` | Platnost nepoužít pro `is_outside_validity`. |
| `inspector_current_flag_mismatch` | `IS_CURRENT = 'Y'`, ale `VALID_TO` je v minulosti, nebo naopak. | `warning` | Pro výpočty používat `VALID_FROM` a `VALID_TO`, ne zdrojový příznak. |

#### `silver.prepravni_kontrola`

| `rule_id` | Podmínka | Závažnost | Reakce |
| --- | --- | --- | --- |
| `time_no_date` | Čas kontroly má technické datum 1970. | `warning` | Okamžik složit z `INSPECTION_DATE` a časové složky ([§ 3.2](#32-převod-času-podle-zdroje)). |
| `inspection_outside_validity` | Místní datum kontroly je mimo období platnosti revizora. | `warning` | Řádek zůstane s `is_outside_validity = true` (otázka 7). |
| `identification_missing` | `IDENTIFICATION_PROVIDED = 'N'`. | `warning` | Případ se do recidivy nepočítá, vykazuje se zvlášť (otázka 8). |
| `paid_on_site_no_payment` | `PAID_ON_SITE = 'Y'`, ale k pohledávce neexistuje úspěšná platba v den kontroly. | `warning` | Evidovat jako nesoulad procesu (otázka 14). |
| `line_unmapped` | `LINE_ID` a `TRANSPORT_MODE` nelze přiřadit k `silver.ref_line`. | `warning` | Linka `NULL`, případ vstupuje jen do celosíťových výpočtů. |
| `stop_unmapped` | `STATION_STOP_NAME` nemá potvrzený uzel v `silver.map_internal_stop_to_pid_node`. | `warning` | Uzel `NULL`, případ nevstupuje do prostorových agregací. |
| `impossible_move` | Dvě kontroly téhož revizora do 10 minut na uzlech vzdálených přes 5 km *(prahy k ověření)*. | `warning` | Evidovat pro otázky 7 a 14. |

#### `silver.pohledavka`

| `rule_id` | Podmínka | Závažnost | Reakce |
| --- | --- | --- | --- |
| `surcharge_due_zero` | `SURCHARGE_DUE = 0`. Profilování našlo 46 případů. | `warning` | Ověřit vazbu na uznanou reklamaci. Bez ní evidovat jako vadu. |
| `surcharge_due_gt_original` | `SURCHARGE_DUE > SURCHARGE_ORIGINAL`. | `warning` | Pohledávku vyloučit z výpočtu zvýhodněné úhrady. |
| `surcharge_rate_unknown` | `SURCHARGE_DUE` není 1 200, 1 500 ani 2 000 Kč a nevysvětluje ji reklamace. | `warning` | Evidovat. Nižší částka sama o sobě není chyba (zvýhodněná úhrada). |
| `deadline_order_invalid` | Neplatí `ISSUE_DATE <= DISCOUNT_DEADLINE <= DUE_DATE`. | `warning` | Lhůty nepoužít pro zvýhodněnou úhradu a dobu úhrady. |
| `issue_before_inspection` | `ISSUE_DATE` je dřív než místní datum kontroly. | `warning` | Evidovat. |
| `outstanding_negative` | `OUTSTANDING_AMOUNT < 0`. | `warning` | Zůstatek `NULL`, evidovat jako přeplatek. |
| `outstanding_mismatch` | `OUTSTANDING_AMOUNT` se liší od `SURCHARGE_DUE` minus úspěšné platby s ohledem na rozhodnuté reklamace. | `warning` | Pro výpočty použít doložené platby. Snížení po uznané reklamaci je očekávaný stav. |
| `multiple_receivables_per_case` | Jedna kontrola má víc pohledávek. | `warning` | Ověřit kardinalitu (k ověření). |

#### `silver.platba`

| `rule_id` | Podmínka | Závažnost | Reakce |
| --- | --- | --- | --- |
| `payment_amount_nonpositive` | Úspěšná platba má `PAYMENT_AMOUNT <= 0`. | `warning` | Nezapočítat do čistého výnosu. |
| `payment_exceeds_due` | Součet úspěšných plateb pohledávky přesahuje `SURCHARGE_DUE` plus náklady vymáhání. | `warning` | Evidovat přeplatek (otázka 14). |
| `payment_before_inspection` | `PAYMENT_TIMESTAMP` je dřív než okamžik kontroly. | `warning` | Platbu nepoužít pro dobu úhrady. |
| `payment_reference_duplicate` | `TRANSACTION_REFERENCE` se opakuje u různých plateb. | `warning` | Evidovat jako podezření na duplicitní platbu. |
| `payment_vs_missing` | Bankovní převod nemá `VARIABLE_SYMBOL`. | `warning` | Evidovat jako nespárovatelnou platbu. |

#### `silver.collection_vymahani`

| `rule_id` | Podmínka | Závažnost | Reakce |
| --- | --- | --- | --- |
| `collection_amount_negative` | `AMOUNT_AT_ACTION < 0` nebo `ADDITIONAL_COST < 0`. | `warning` | Částku `NULL`. |
| `collection_before_due` | Krok vymáhání má `ACTION_DATE` před `DUE_DATE` pohledávky. | `warning` | Evidovat. |
| `collection_step_order` | Pozdější krok (např. exekuce) má dřívější datum než předchozí krok (upomínka). | `warning` | Pro cestu vymáhání použít pořadí podle data, evidovat. |
| `collection_after_full_payment` | Krok vymáhání je až po plné úhradě pohledávky. | `warning` | Evidovat (otázka 14). |
| `collection_status_combo_unknown` | Kombinace `ACTION_TYPE` × `STATUS` není v číselníku konečných stavů. | `warning` | Pohledávku vykázat jako neurčenou pro nevymahatelnost. |

#### `silver.claim_reklamace_pokuty`

| `rule_id` | Podmínka | Závažnost | Reakce |
| --- | --- | --- | --- |
| `claim_resolved_no_time` | Rozhodnutá reklamace nemá `RESOLVED_AT`. | `warning` | Doba vyřízení `NULL`. |
| `claim_resolved_before_submitted` | `RESOLVED_AT < SUBMITTED_AT`. | `warning` | Doba vyřízení `NULL`. |
| `claim_resolution_status_mismatch` | `RESOLUTION` je vyplněné u otevřené reklamace, nebo chybí u rozhodnuté. | `warning` | Reklamaci vykázat zvlášť mimo úspěšnost. |
| `claim_surcharge_increased` | `SURCHARGE_AFTER > SURCHARGE_BEFORE`. | `warning` | Evidovat. |
| `claim_refund_without_acceptance` | `REFUND_AMOUNT > 0` u zamítnuté reklamace. | `warning` | Evidovat (otázka 14). |
| `claim_before_inspection` | `SUBMITTED_AT` je dřív než okamžik kontroly. | `warning` | Evidovat. |

#### `silver.refund`

| `rule_id` | Podmínka | Závažnost | Reakce |
| --- | --- | --- | --- |
| `refund_without_accepted_claim` | Vratka patří k reklamaci, která není uznaná úplně ani zčásti. | `warning` | Nezapočítat do čistého výnosu, evidovat (otázka 14). |
| `refund_exceeds_payment` | `REFUND_AMOUNT` je vyšší než částka původní platby. | `warning` | Evidovat. |
| `refund_case_mismatch` | Původní platba a reklamace patří k různým kontrolám. | `warning` | Vratku nepoužít ve výpočtu za pohledávku. |
| `refund_completed_no_time` | Dokončená vratka nemá `REFUND_TIMESTAMP`. | `warning` | Čas vratky `NULL`. |
| `refund_before_claim_resolution` | `REFUND_TIMESTAMP` je dřív než `RESOLVED_AT` reklamace. | `warning` | Evidovat. |

### 11.4 Aplikace a prodej (S2)

#### `silver.ticket_sale` a `silver.ticket_sale_status_observation`

| `rule_id` | Tabulka | Podmínka | Závažnost | Reakce |
| --- | --- | --- | --- | --- |
| `test_record` | `ticket_sale`, `app_*` | Identifikátor má testovací tvar (např. `TS_TEST_`, `TM_TEST_`). | `quarantine` | Testovací záznam nejde do Silver. |
| `sale_price_unusual` | `ticket_sale` | Cena je mimo očekávaný rozsah pro typ jízdenky a kategorii *(rozsah k ověření)*. | `warning` | Automaticky neopravovat ([§ 5.2](#52-reakce-při-porušení-pravidla)). |
| `validity_minutes_invalid` | `ticket_sale` | `VALIDITY_MINUTES` chybí nebo je `<= 0`. | `warning` | Prodej nepoužít pro stav jízdenky při kontrole. |
| `record_delay_negative` | `ticket_sale` | První pozorované `CREATED_AT` je dřív než čas prodeje. | `warning` | Zpoždění záznamu `NULL` (otázka 10). |
| `record_delay_extreme` | `ticket_sale` | Zpoždění záznamu je delší než 30 dní *(k ověření)*. | `warning` | Vykázat zvlášť mimo rozdělení zpoždění. |
| `status_observation_duplicate` | `ticket_sale_status_observation` | Pro jeden prodej a dávku existuje víc stavů. | `block` | Zastavit zápis tabulky. |
| `status_regression` | `ticket_sale_status_observation` | Stav v pozdější dávce se vrací z konečného stavu (storno, vrácení) na úspěšný. | `warning` | Evidovat k ověření významu stavů. |

#### Účty, relace a události aplikace

| `rule_id` | Tabulka | Podmínka | Závažnost | Reakce |
| --- | --- | --- | --- | --- |
| `app_user_key_collision` | `app_user` | Různá `APP_USER_ID` dávají po normalizaci stejný vstup HMAC. | `block` | Zastavit zápis, upravit normalizaci. |
| `registration_after_first_session` | `app_user` | Čas registrace je pozdější než první relace účtu. | `warning` | Evidovat. |
| `crm_id_not_found` | `map_app_user_to_passenger` | `PERSON_CRM_ID` účtu neexistuje v `CESTUJICI`. | `warning` | Výsledek mapy `unmatched`. |
| `session_end_before_start` | `app_session` | Konec relace je dřív než začátek. | `warning` | Délka relace `NULL`. |
| `event_outside_session` | `app_event` | Čas události leží mimo interval její relace. | `warning` | Evidovat. |
| `event_sequence_invalid` | `app_event` | Úspěšný nákup bez předchozího zahájení platby v téže relaci. | `warning` | Evidovat pro nákupní trychtýř (otázka 12). |
| `campaign_sent_negative` | `app_campaign` | `SENT_COUNT < 0`. | `warning` | Hodnota `NULL`. |
| `rating_out_of_range` | `app_store_review` | `RATING` mimo 1–5. | `quarantine` | Recenze do karantény. |

### 11.5 Doprava a kontext (S3)

| `rule_id` | Tabulka | Podmínka | Závažnost | Reakce |
| --- | --- | --- | --- | --- |
| `coords_invalid` | `gtfs_stop_hist`, `pid_stop`, `pid_stop_group` | Souřadnice chybí nebo leží mimo oblast PID *(rozsah k ověření)*. | `warning` | Souřadnice `NULL`, uzel nevstupuje do vzdálenostních výpočtů. |
| `gtfs_snapshot_incomplete` | `gtfs_*_hist` | Ve snímku chybí některý ze souborů `agency`, `routes`, `stops`. | `block` | Snímek nepoužít pro uzavírání verzí. |
| `route_agency_dangling` | `gtfs_route_sub_agency_hist` | Dvojice odkazuje na linku nebo dopravce, který ve stejném snímku neexistuje. | `warning` | Dvojici nepoužít. |
| `pid_stop_without_group` | `pid_stop` | Nástupiště nepatří žádnému uzlu. | `warning` | Jako `orphan_fk`. |
| `zone_code_unknown` | `pid_stop_zone` | Kód pásma není v `silver.ref_tariff_zone`. | `warning` | Jako `ref_unknown`. |
| `district_ambiguous` | `map_pid_stop_group_to_city_district` | Uzel leží na hranici nebo ve více městských částech. | `warning` | Výsledek `ambiguous`. |
| `district_geometry_invalid` | `ref_city_district` | Geometrie městské části je neplatná nebo prázdná. | `block` | Zastavit prostorové přiřazení. |
| `weather_hour_gap` | `openmeteo_weather` | V hodinové řadě chybí hodina. | `warning` | Hodinu vykázat jako bez počasí. |
| `weather_value_out_of_range` | `openmeteo_weather` | Teplota mimo −40 až 45 °C nebo záporné srážky. | `warning` | Hodnota `NULL`. |
| `weather_tz_undocumented` | `openmeteo_weather` | Chybí doklad o časové zóně požadavku. | `warning` | `_tz_verified = false`. |
| `holiday_year_missing` | `ref_holiday` | Pro analyzovaný rok nejsou svátky. | `warning` | Výsledky otázky 4 za daný rok označit jako neúplné. |
| `csu_total_mismatch` | `csu_*` | Součet skupin nesedí s celkem za stejné období a území. | `warning` | Použít jen celek. |
| `submission_subcategory_mismatch` | `podnet_cestujiciho` | Podkategorie nepatří ke kategorii. | `warning` | Podkategorie `NULL`. |
| `submission_resolved_before_submitted` | `podnet_cestujiciho` | `RESOLVED_AT < SUBMITTED_AT`. | `warning` | Doba vyřízení `NULL`. |
| `incident_after_submission` | `podnet_cestujiciho` | Datum incidentu je po podání podnětu. | `warning` | Datum incidentu `NULL`. |
| `free_text_pii` | `podnet_cestujiciho` (kontrola nad Bronze) | Odvozovaný údaj z `SUBMISSION_TEXT` by obsahoval e-mail, telefon nebo jméno. | `warning` | Text se do Silver nepřenáší (`drop` nebo `derive`), nález se eviduje bez hodnoty. |

### 11.6 Vazba pravidel na otázky

| Otázka | Pravidla, ze kterých vychází |
| --- | --- |
| 14 – spolehlivost systémů DPP | Všechna pravidla se závažností `warning` a `quarantine` přes `meta.dq_issue`. Finanční dopad pravidel nad tabulkami `pohledavka`, `platba`, `refund` a `claim_reklamace_pokuty`. |
| 5, 8 – úhrada a recidiva | `surcharge_*`, `deadline_order_invalid`, `outstanding_*`, `payment_*`, `collection_*`, `identification_missing`. |
| 6 – reklamace a vratky | `claim_*`, `refund_*`. |
| 7 – revizoři | `inspection_outside_validity`, `inspector_*`, `impossible_move`. |
| 1, 2 – lokace | `line_unmapped`, `stop_unmapped`, `map_*`, `coords_invalid`, `district_ambiguous`. |
| 10, 11 – prodej a aplikace | `record_delay_*`, `status_*`, `validity_minutes_invalid`, `crm_id_not_found`, `test_record`. |

## 12. Business definice

Tabulka vychází z výstupu Squadu 4 ([kap. 16](#16-podklady)) a mapuje pojmy na tabulky a sloupce sjednoceného modelu. Čitatel a jmenovatel používají stejnou kohortu a referenční datum. Platby, vratky a kroky vymáhání se před spojením agregují na potřebné zrno. Pracovní volby jsou označené přímo u výpočtu.

| Pojem | Význam | Výpočet | Zdroj |
| --- | --- | --- | --- |
| **Čistý výnos z přirážek** | Částka, která DPP z přirážek skutečně zůstala. | **1.** Za každou pohledávku sečíst platby `SUCCESS`. Osiřelé platby vykázat v DQ. **2.** Samostatně sečíst vratky `COMPLETED` po uznané reklamaci. Vratku přiřadit přes původní platbu a ověřit, že její reklamace patří ke stejnému případu. **3.** Odečíst součet vratek od součtu plateb za pohledávku a výsledek přiřadit měsíci kontroly. **4.** Náklady vymáhání uvést samostatně a ověřit, zda jsou v částce platby zahrnuté. | `silver.platba` (`payment_amount`, `payment_status`, `receivable_sk`, `payment_sk`), `silver.refund` (`refund_amount`, `refund_status`, `payment_sk`, `claim_sk`), `silver.claim_reklamace_pokuty`, `silver.pohledavka` a `silver.prepravni_kontrola` (`inspection_case_sk`, místní datum kontroly). Náklady z `silver.collection_vymahani.additional_cost`. |
| **Výtěžnost** | Podíl předepsaných přirážek, který se podařilo vybrat po odečtení dokončených vratek. | **1.** Vymezit stejnou kohortu pohledávek a období pro čitatel i jmenovatel. Pracovně vykázat zrušené pohledávky mimo oba součty. **2.** Čistý výnos vydělit součtem předepsaných částek `surcharge_due`. Při nulovém jmenovateli vrátit `NULL`. **3.** Pro finální metodiku potvrdit, zda jmenovatel upravit o snížení po uznané reklamaci. | Výpočet čistého výnosu, `silver.pohledavka` (`receivable_sk`, `surcharge_due`, `surcharge_original`, `status`) a `silver.claim_reklamace_pokuty.surcharge_after` pro posouzení alternativního jmenovatele. |
| **Nevymahatelná pohledávka** | Pohledávka, u které vymáhání doloženě skončilo a zůstal neuhrazený dluh. | **1.** K referenčnímu datu vyhledat doloženou konečnou kombinaci kroku a stavu vymáhání. **2.** Zahrnout pohledávky s kladným zůstatkem mimo zrušené případy. Pro stav k načtení použít `outstanding_amount`. **3.** Otevřenou exekuci vykázat jako probíhající. Pokud konečný stav nelze z dat určit, vykázat pohledávku jako neurčenou. | `silver.collection_vymahani` (`receivable_sk`, `action_type`, `action_date`, `status`) a `silver.pohledavka` (`status`, `outstanding_amount`). |
| **Recidivista** | Identifikovaná osoba s alespoň dvěma případy kontroly bez platné jízdenky v posledních 12 kalendářních měsících. | **1.** K referenčnímu datu vybrat případy z posledních 12 kalendářních měsíců s doloženou totožností (zdrojové `Y`). **2.** Zahrnout uhrazené i neuhrazené případy. Vyřadit doložené zrušení přestupku a zvlášť vykázat kontroly bez doložené totožnosti a částečně uznané reklamace s nejasným dopadem. **3.** Spočítat unikátní případy po `passenger_key`. Jako recidivistu zařadit osobu se dvěma a více takovými případy. U neúplného okna uvést pokryté období. | `silver.prepravni_kontrola` (`inspection_case_sk`, `passenger_key`, místní datum kontroly, `identification_provided`) a `silver.claim_reklamace_pokuty` (`inspection_case_sk`, `claim_status`, `resolution`, `surcharge_after`). |
| **Zvýhodněná úhrada** | Skutečně zaplacená nižší tarifní přirážka na místě nebo ve zvýhodněné lhůtě. | **1.** Ověřit, že `0 < surcharge_due < surcharge_original`. **2.** Sečíst úspěšné úhrady na místě nebo nejpozději v místní den `discount_deadline` včetně. Součet musí dosáhnout zvýhodněné částky. **3.** Přiznanou sazbu bez plné úhrady a snížení částky pouze z titulu reklamace vykázat zvlášť. | `silver.pohledavka` (`surcharge_original`, `surcharge_due`, `discount_deadline`), `silver.platba` (`receivable_sk`, `payment_amount`, `payment_status`, `payment_at`), `silver.prepravni_kontrola.paid_on_site` a `silver.claim_reklamace_pokuty.surcharge_after`. |
| **Doba úhrady** | Počet místních kalendářních dní od kontroly do plné úhrady pohledávky. | **1.** Seřadit platby `SUCCESS` podle času a průběžně sčítat jejich částky. **2.** Vybrat první platbu, kterou kumulované úhrady dosáhly kladné částky splatné v čase té platby. **3.** Od místního data této platby odečíst místní datum kontroly. Potvrzená úhrada na místě má 0 dní a neuhrazené případy mají `NULL`. **4.** Případy uzavřené samotným snížením dluhu po reklamaci vykázat zvlášť. | `silver.prepravni_kontrola` (místní datum kontroly, `paid_on_site`), `silver.platba` (`receivable_sk`, `payment_at`, `payment_amount`, `payment_status`), `silver.pohledavka.surcharge_due` a `silver.claim_reklamace_pokuty` (`resolved_at`, `surcharge_after`). |
| **Úspěšná reklamace** | Vyřízená reklamace uznaná úplně nebo zčásti. | **1.** Vybrat unikátní reklamace s `claim_status = RESOLVED` a výsledkem `ACCEPTED`, `PARTIALLY_ACCEPTED` nebo `REJECTED`. **2.** Pro každý důvod vydělit počet reklamací s výsledkem `ACCEPTED` nebo `PARTIALLY_ACCEPTED` počtem všech vybraných reklamací daného důvodu. **3.** Otevřené, stažené a nerozhodnuté reklamace vykázat zvlášť. | `silver.claim_reklamace_pokuty` (`claim_sk`, `claim_reason`, `claim_status`, `resolution`). |
| **Doba vyřízení reklamace** | Čas od podání do rozhodnutí o reklamaci. | **1.** Vybrat rozhodnuté reklamace. **2.** Vypočítat `resolved_at − submitted_at` v hodinách. Chybějící nebo zápornou délku vykázat v DQ. **3.** Překročení lhůty vyhodnotit po potvrzení použitelné hranice. | `silver.claim_reklamace_pokuty` (`claim_sk`, `claim_status`, `submitted_at`, `resolved_at`). |
| **Aktivní uživatel** | Účet aplikace s alespoň jednou doloženou relací v posledních 30 dnech. | **1.** Stanovit referenční okamžik a 30denní okno, které jím končí. Pro srovnávaná období použít společné časové pokrytí. **2.** Vybrat relace začínající v okně a spočítat unikátní `app_user_key` s alespoň jednou relací. **3.** Relace bez doloženého účtu vykázat v DQ. | `silver.app_session` (`session_id`, `app_user_key`, `session_start_at`) a `silver.app_user` (`app_user_key`). |
| **Zpoždění záznamu** | Doba mezi uskutečněním prodeje a jeho prvním pozorovaným zápisem. | **1.** Deduplikovat prodeje na `ticket_sale_id` a určit první pozorované `CREATED_AT`. **2.** Ověřit zdrojový význam `CREATED_AT` a porovnatelnost časů. Vypočítat `CREATED_AT − sale_at` v minutách. **3.** Záporné, chybějící nebo časově nedoložené hodnoty vykázat v DQ mimo rozdělení zpoždění. | `silver.ticket_sale` (`ticket_sale_id`, `sale_at`, první pozorované `CREATED_AT` z dávek `TICKET_SALE`). |
| **Stabilní hotspot** | Linka nebo uzel, kde se v téže hodině opakovaně koncentrují kontroly s přirážkou vzhledem k počtu prodejů. | **1.** Agregovat případy kontroly s přirážkou a deduplikované úspěšné prodeje na stejné zrno. Po lince × hodině a uzlu × hodině počítat samostatně. **2.** V každé skupině vydělit počet případů kontroly počtem prodejů. Prodeje bez lokace vykázat na úrovni sítě. **3.** Vyřadit skupiny s nulovým či nedoloženým jmenovatelem a uplatnit dohodnutou minimální četnost. **4.** Pracovně označit místo za stabilní hotspot, pokud se v dané hodině dostane do horních 5 % alespoň ve 4 ze 7 celých společných měsíců. | `silver.prepravni_kontrola`, `silver.ticket_sale`, `silver.ticket_sale_status_observation`, `silver.ref_line` a `silver.map_internal_stop_to_pid_node`. |
| **Stav jízdenky z aplikace v okamžiku kontroly** | Jedna kategorie na kontrolu podle jízdenek doložených pro potvrzený účet cestujícího. | **1.** Ověřit účet a časové pokrytí. Při chybějícím ověření účtu nebo neúplném pokrytí uvést **neznámý stav**. **2.** Pro potvrzený účet vybrat doložené prodeje. Pro prošlé a neaktivované jízdenky použít pracovní okno 72 hodin před kontrolou. Pokud nelze rozhodnout dopad storna nebo vratky na stav při kontrole, uvést **neznámý stav**. Poslední stav prodeje dokládá stav pouze v čase jeho pozorování. **3.** Za platnou považovat jízdenku koupenou nejpozději při kontrole, pokud čas kontroly leží v intervalu `[aktivace, aktivace + délka platnosti)`. Použít první doloženou aktivaci a délku platnosti konkrétního prodeje. **4.** Při více kandidátech použít pořadí platná, koupená a dosud neaktivovaná, prošlá a koupená do pěti minut po kontrole. Nákup a aktivaci v těchto pěti minutách evidovat i zvlášť. **5.** Při úplném pokrytí bez kandidáta uvést **bez doložené jízdenky v aplikaci**. | `silver.prepravni_kontrola` (`inspected_at`, `passenger_key`), `silver.map_app_user_to_passenger`, `silver.app_user`, `silver.app_session`, `silver.app_event` (`event_name`, `event_at`, `ticket_sale_id`), `silver.ticket_sale` (`sale_at`, `validity_minutes`) a `silver.ticket_sale_status_observation` (čas a stav pozorování). |

### 12.1 Definice pro volitelné otázky

| Pojem | Význam | Výpočet | Zdroj |
| --- | --- | --- | --- |
| **Index pokrytí kontrolami** (Q2) | Intenzita kontrol v tarifním pásmu nebo městské části vzhledem k velikosti sítě. | **1.** Přiřadit kontroly k potvrzenému uzlu a přes něj k pásmu a městské části. **2.** Za oblast spočítat kontroly za období. **3.** Vydělit počtem unikátních nástupišť a zvlášť počtem obsluhujících linek v oblasti. **4.** Uzel bez kontroly za celé období označit jako nekontrolovaný. | `silver.prepravni_kontrola`, `silver.map_internal_stop_to_pid_node`, `silver.pid_stop`, `silver.pid_stop_zone`, `silver.pid_stop_line`, `silver.map_pid_stop_group_to_city_district` |
| **Kategorie počasí** (Q3) | Třída hodinového počasí pro srovnání prodejů. | Pracovní prahy: **déšť** při srážkách nad 1 mm/h, **mráz** pod 0 °C, **horko** nad 30 °C, jinak **běžné**. Při souběhu má přednost déšť. Prahy jsou pracovní a zapisují se do `meta.dq_rule` jako konfigurace. | `silver.openmeteo_weather` |
| **Typ dne** (Q4) | Rozlišení místního kalendářního dne na svátek, víkend a pracovní den. | **1.** Svátek podle `silver.ref_holiday`. **2.** Jinak sobota a neděle jako víkend. **3.** Ostatní dny pracovní. Svátek připadající na víkend se vykazuje jako svátek. | `silver.ref_holiday`, místní datum události |
| **Turistický index** (Q4) | Měsíční ukazatel turistické poptávky z vlastních dat DPP. | **1.** Za měsíc spočítat podíl úspěšných prodejů jízdenek na 24 a 72 hodin na všech úspěšných prodejích. **2.** Spočítat podíl kontrolovaných osob se zemí registrace mimo CZ. **3.** Oba podíly normalizovat na průměr období (= 100) a zprůměrovat. **4.** Srovnat s měsíční návštěvností ubytování ČSÚ korelací, je-li řada souběžná. | `silver.ticket_sale`, `silver.ref_ticket_type`, `silver.prepravni_kontrola`, `silver.cestujici`, `silver.csu_ubytovani_turismus` |
| **Aktivní den revizora** (Q7) | Místní kalendářní den, ve kterém revizor provedl aspoň jednu kontrolu. | Výkon revizora = počet kontrol ÷ počet aktivních dnů. Odlehlý revizor má podíl reklamací vzdálený od průměru o víc než 2 směrodatné odchylky. | `silver.prepravni_kontrola`, `silver.claim_reklamace_pokuty` |
| **Nemožný přesun** (Q7) | Dvojice kontrol téhož revizora, kterou nelze fyzicky stihnout. | Dvě po sobě jdoucí kontroly téhož revizora do 10 minut na potvrzených uzlech vzdálených přes 5 km (vzdálenost vzdušnou čarou ze souřadnic uzlů). Prahy jsou pracovní, pravidlo `impossible_move`. | `silver.prepravni_kontrola`, `silver.map_internal_stop_to_pid_node`, `silver.pid_stop_group` |
| **Nákupní trychtýř** (Q12) | Posloupnost kroků nákupu v aplikaci podle verze a OS. | **1.** V relaci identifikovat kroky výběr jízdenky → zahájení platby → dokončení nákupu podle `event_name`. **2.** Za verzi a OS spočítat podíl relací, které dosáhly každého kroku. **3.** Odpad = relace s krokem *n* bez kroku *n + 1*. **4.** Ztracené tržby odhadnout cenou vybrané jízdenky u odpadlých relací, pokud je doložená. | `silver.app_session`, `silver.app_event`, `silver.ref_app_event_type`, `silver.ticket_sale` |
| **Kohortní retence** (Q13) | Podíl účtů z kohorty registrace, které jsou aktivní v pozdějším měsíci. | **1.** Kohorta = měsíc registrace × zdroj registrace. **2.** Pro měsíc *k* po registraci spočítat podíl účtů s aspoň jednou relací v daném měsíci. **3.** Měsíce mimo časové pokrytí dat nevyhodnocovat. | `silver.app_user`, `silver.app_session` |
| **Převedený zákazník** (Q15) | Cestující s přirážkou, který se po kontrole stal zákazníkem aplikace. | U spárovaných osob: registrace účtu nebo aspoň dva úspěšné nákupy v aplikaci do 30, resp. 90 dnů po kontrole. Kohorta pro okno zahrnuje jen kontroly, po kterých má data úplné pokrytí okna. | `silver.prepravni_kontrola`, `silver.map_app_user_to_passenger`, `silver.app_user`, `silver.ticket_sale` |
| **Téma podnětu** (Q16) | Hlavní téma podnětu cestujícího. | Použít zdrojovou kategorii a podkategorii podle `silver.ref_submission_category` a `silver.ref_submission_subcategory`. Text se do Silver nepřenáší. Doba odpovědi = `resolved_at − submitted_at` v hodinách. | `silver.podnet_cestujiciho`, číselníky podnětů |

## 13. Pokrytí business otázek

Model pokrývá 15 otázek bez závislosti na Golemiu. Znění i číslování vycházejí ze souboru business otázek ([kap. 16](#16-podklady)).

| # | Business otázka | Potřebné tabulky Silver | Jak odpovědět |
| --- | --- | --- | --- |
| **1 · core** | Na kterých linkách a zastávkách a v jakých hodinách se nejčastěji jezdí načerno v poměru k počtu prodaných jízdenek? | `silver.prepravni_kontrola`, `silver.ticket_sale`, `silver.ticket_sale_status_observation`, `silver.ref_line`, `silver.map_internal_stop_to_pid_node` | Kontroly s přirážkou a úspěšné prodeje agregovat odděleně po lince × hodině a uzlu × hodině, pak vypočítat poměr. Stabilní hotspot určit podle [kap. 12](#12-business-definice). Prodeje bez lokace vykázat za síť. Společný výřez pokrývá leden–červenec 2026. |
| 2 | Ve kterých tarifních pásmech a městských částech se kontroluje nejvíc a kde naopak málo vzhledem k provozu? | `silver.prepravni_kontrola`, `silver.map_internal_stop_to_pid_node`, `silver.pid_stop_group`, `silver.pid_stop`, `silver.pid_stop_zone`, `silver.pid_stop_line`, `silver.map_pid_stop_group_to_city_district`, `silver.ref_city_district` | Přiřadit kontroly k uzlům, pásmům a městským částem. Za oblast vydělit počet kontrol počtem unikátních zastávek nebo počtem linek. Ze seznamu uzlů vyhledat ty bez kontrol. Městské části vyhodnotit po doložení hranic. |
| 3 | Mění se prodej jízdenek a volba prodejního kanálu podle počasí? | `silver.ticket_sale`, `silver.ticket_sale_status_observation`, `silver.ref_sales_channel`, `silver.openmeteo_weather` | Deduplikované úspěšné prodeje spojit s počasím podle UTC hodiny a měřicího bodu. Porovnat počet prodejů a podíl aplikace a automatů při různém počasí. Posun o hodinu vyhodnotit po potvrzení časové zóny. |
| 4 | Jak se liší chování cestujících ve svátky, o víkendech a v turistické sezóně (24h a 72h jízdenky, podíl zahraničních osob při kontrolách)? | `silver.ticket_sale`, `silver.ticket_sale_status_observation`, `silver.ref_ticket_type`, `silver.prepravni_kontrola`, `silver.cestujici`, `silver.ref_holiday`. Pro srovnání s ČSÚ `silver.csu_ubytovani_turismus` | Podle místního data porovnat podíl prodejů jízdenek na 24 a 72 hodin a podíl kontrolovaných se zemí registrace mimo ČR. Výsledky rozdělit na svátky, víkendy a ostatní dny. Měsíční srovnání s ČSÚ vyžaduje souběžnou měsíční řadu. |
| **5 · core** | Jak rychle cestující pohledávky platí, kolik jich využije zvýhodněnou úhradu, kolik končí ve vymáhání či exekuci? Jaká je výtěžnost podle cesty vymáhání? | `silver.prepravni_kontrola`, `silver.pohledavka`, `silver.platba`, `silver.collection_vymahani`, `silver.claim_reklamace_pokuty`, `silver.refund` | Po měsíci kontroly sestavit křivku plných úhrad po 0, 15, 30, 60 a 90 dnech a spočítat zvýhodněné úhrady, vymáhání a exekuce. Výtěžnost porovnat popisně podle cest vymáhání. Platbu přiřadit nejvýše jednomu prokazatelně předcházejícímu kroku. |
| **6 · core** | Které důvody reklamací nejčastěji uspějí, jak dlouho trvá vyřízení a kolik peněz se vrací? Kolik vratek selhalo a proč? | `silver.claim_reklamace_pokuty`, `silver.refund`, `silver.platba`, `silver.ref_payment_method` | Podle důvodu spočítat úspěšnost a dobu vyřízení. Snížení přirážky a částky dokončených vratek vykázat zvlášť. Počty selhaných vratek seskupit podle způsobu původní platby. Zdroj neobsahuje důvod selhání. |
| 7 | Jsou mezi revizory výrazné rozdíly ve výkonu, podílu případů s asistencí policie nebo v podílu reklamací? Kontrolují revizoři i mimo období své platnosti? | `silver.revizor`, `silver.prepravni_kontrola`, `silver.claim_reklamace_pokuty`, `silver.map_internal_stop_to_pid_node`, `silver.pid_stop_group` | Za revizora spočítat kontroly na aktivní den, podíl asistencí policie a podíl reklamací. Datum kontroly porovnat s platností oprávnění. Přes souřadnice uzlů vyhledat kontroly téhož revizora do 10 minut vzdálené přes 5 km. |
| **8 · core** | Kolik je opakovaných černých pasažérů a liší se jejich platební morálka od ostatních? | `silver.cestujici`, `silver.prepravni_kontrola`, `silver.claim_reklamace_pokuty`, `silver.pohledavka`, `silver.platba`, `silver.collection_vymahani` | Určit počet recidivistů podle `passenger_key` a definice z [kap. 12](#12-business-definice). Porovnat jejich podíl plných úhrad a dobu úhrady s ostatními. V jednotném okně sledovat četnost opakování a medián intervalu do další kontroly podle vyřízení první pohledávky. |
| 10 | Která zařízení a kanály mají nejvíc zrušených či vrácených transakcí a jak pozdě dorážejí záznamy o prodeji do databáze? | `silver.ticket_sale`, `silver.ticket_sale_status_observation`, `silver.ref_sales_channel` | Po zařízení a kanálu spočítat jedinečné stornované a vrácené prodeje. Vyhodnotit rozložení zpoždění z prvního zápisu včetně podílů přes 1, 2 a 3 dny. Shluky storen lze přibližně hledat podle času prodeje. |
| **11 · core** | Kolik pokutovaných cestujících mělo v době kontroly mobilní aplikaci a co v ní měli: platnou, neaktivovanou, prošlou, nebo až po kontrole koupenou jízdenku? Odpovídá tomu výsledek jejich reklamací? | `silver.prepravni_kontrola`, `silver.map_app_user_to_passenger`, `silver.app_user`, `silver.app_session`, `silver.app_event`, `silver.ticket_sale`, `silver.ticket_sale_status_observation`, `silver.claim_reklamace_pokuty` | Ověřit existenci potvrzeného účtu k času kontroly a přes relace přejít k událostem a prodejům. Vyhodnotit jeden stav jízdenky na kontrolu podle [kap. 12](#12-business-definice). Připojit výsledek reklamace přes `inspection_case_sk` a zvlášť vykázat počty osob a pokrytí párováním. |
| 12 | Které verze aplikace a operační systémy mají nejvíc neúspěšných plateb a pádů, kde uživatelé opouštějí nákup a jak se to projevuje v hodnocení v obchodech? | `silver.app_session`, `silver.app_event`, `silver.app_store_review`, `silver.ref_store`. Pro odhad tržeb `silver.ticket_sale` | Po verzi a OS porovnat pády, neúspěšné platby, odpad v nákupním trychtýři a hodnocení. Trychtýř počítat po pokusu, případně po relaci. Odhad ztracených tržeb podmínit dostupnou cenou. |
| 13 | Jak se vyvíjí počet aktivních uživatelů aplikace a jejich věrnost podle zdroje registrace a jak fungují push kampaně? | `silver.app_user`, `silver.app_session`, `silver.app_event`, `silver.app_campaign`. Pro odhad expozice `silver.app_user_hist` | Tvořit kohorty podle měsíce a zdroje registrace a měřit 30denní aktivitu a retenci. K doložené relaci kampaně přiřadit nákup do 24 hodin. Únavu z push lze odhadnout, protože seznam skutečných příjemců není dostupný. |
| 14 | Které provozní systémy a procesy DPP vytvářejí nejvíc vadných záznamů a jaký mají finanční dopad? | `meta.dq_rule`, `meta.dq_results`, `meta.dq_issue`, `silver.quarantine_<tabulka>` | Podle systému, pravidla a období oddělit počet nálezů, dotčených řádků a jejich částky. Při více nálezech na stejném řádku počítat částku jednou. Kanál, zařízení či revizora dohledat v dotčené tabulce přes klíč a verzi řádku. |
| 15 | Kolik pokutovaných cestujících si do 30 a 90 dní po kontrole založí účet v aplikaci nebo v ní začne pravidelně kupovat jízdenky? Liší se to podle způsobu vyřízení přirážky (na místě, vymáhání, reklamace)? Mají tito zákazníci méně dalších kontrol bez jízdenky? | `silver.prepravni_kontrola`, `silver.pohledavka`, `silver.platba`, `silver.collection_vymahani`, `silver.claim_reklamace_pokuty`, `silver.map_app_user_to_passenger`, `silver.app_user`, `silver.app_session`, `silver.app_event`, `silver.ticket_sale`, `silver.ticket_sale_status_observation` | U spárovaných osob sledovat registrace, opakované úspěšné nákupy a další kontroly do 30 a do 90 dnů. Výsledky rozdělit podle způsobu vyřízení přirážky. Pro každé okno použít samostatnou kohortu s úplným pokrytím. |
| 16 | Jaká jsou hlavní témata podnětů a stížností cestujících? Jak se jejich podíl mění po měsících? Jak rychle DPP odpovídá a liší se to podle tématu nebo linky? Týkají se stížnosti na revizory častěji případů, které skončily reklamací? | `silver.podnet_cestujiciho`, `silver.ref_submission_category`, `silver.ref_submission_subcategory`, `silver.ref_line`, `silver.prepravni_kontrola`, `silver.claim_reklamace_pokuty` | Po měsíci podání, tématu a lince spočítat podíly podnětů a čas od podání do vyřízení. Stížnosti na revizory porovnat s reklamovanými kontrolami po lince a měsíci. Přímá vazba podnětu na kontrolu ve zdroji chybí. |

## 14. Požadavky na Bronze

Vstupní kontrakt pro Silver. Harmonogram ingestu vychází z [Review 4](https://github.com/leonidfilippov/dpp-silver-standard/blob/f1657f86553d1a276e4af87f96d6729cf4a1b9ef/Podklady%20a%20materialy/Guildy_a_squady_review4.pdf) a [standardu Bronze](bronze.md). Potvrzení s Bronze a Governance je sledováno v [issue #3](https://github.com/leonidfilippov/dpp-silver-standard/issues/3).

### 14.1 Vstupy a jejich stav

| Vstup | Co potřebuje Silver | Stav a důvod |
| --- | --- | --- |
| Všechny zdroje | Uchovat zdrojové hodnoty a verze v Bronze. Každý řádek má `_source`, `_run_id` a `_ingested_at` jako ISO 8601 v UTC. Běh je dohledatelný v `meta.run_log`. Surové odpovědi API a archivy uchovat ve Files. | Standard Bronze. Bez zachování původu a verzí nelze spolehlivě přepočítat Silver. Změnu schématu a neúspěšný ingest zaznamenat. |
| Fabric SQL | Jedno plné ověřené načtení všech devíti tabulek. Uchovat oba druhy zdrojových klíčů, časové a finanční hodnoty bez ztráty významu. Jsou-li v existující kopii pouze metadata `_loaded_at`, převést kopii podle standardu Bronze a původní čas načtení zachovat v `_ingested_at`. | Review 4 a standard Bronze. Zdroj se kvůli migraci ani profilaci znovu nečte. Historie se rekonstruuje z datovaných událostí. |
| Azure SQL | Dvě načtení za kurz. První je plné, při druhém se malé tabulky včetně `APP_USER` načtou celé a velké přírůstkově. Každá dávka má vlastní `_run_id`, starší záznamy se zachovají. | Review 4 a standard Bronze. Druhá úplná dávka účtů je potřebná pro pozorované změny profilu. |
| `TICKET_SALE` | Uchovat `TICKET_SALE_ID`, technické ID, `SALE_TIMESTAMP`, `CREATED_AT`, `UPDATED_AT` a stav v obou dávkách. Pro druhý běh standard Bronze používá watermark a třídenní překryv. | Rozhodnuto: watermark je `UPDATED_AT` a překryv 3 dny. Předpoklad: pozdě zapsaný prodej má nový `UPDATED_AT`, takže se načte i se starším `SALE_TIMESTAMP`. Řádky s prázdným nebo nečitelným časem se načítají zvlášť (standard Bronze, kap. 2.1). První zápis je potřeba pro Q10 a stavy po dávkách pro Q11. |
| Časová pásma | Časy ponechat jako ve zdroji. Doložit zónu v `meta.sources.source_timezone` a evidovat stav ověření. U API zaznamenat také parametr zóny nebo dokumentovaný výchozí režim. | Fabric SQL `Europe/Prague` podle profilování. Azure SQL **k ověření** pro přesné porovnání aplikace, prodeje, kontrol a počasí. |
| GTFS a seznam PID | U obou snímků GTFS uložit `_snapshot_date`, ZIP a tabulky `agency`, `routes`, `stops` a pokud je dostupné rozšíření `route_sub_agencies`. Seznam PID ve stejné dny jako GTFS, se zastávkami, uzly, pásmy a vazbou na linky. Silver z něj použije nejnovější úplný snímek. | Review 4 a standard Bronze. Druhý GTFS snímek po změně jízdního řádu je v harmonogramu 14.–20. 12. Pro Q1 a Q7 ověřit stabilitu ID a pokrytí spojení na PID. |
| Historické počasí, hranice MČ, svátky a ČSÚ | Open-Meteo pro období prodejů v UTC, hranice MČ v GeoJSON, svátky za roky 2026 a 2027 a měsíční údaje ČSÚ za srovnatelné období, pokud jsou dostupné. ČSÚ je v Bronze za všechna území, Prahu vybírá Silver. | Q2–Q4. **K ověření:** dostupnost hranic MČ v Bronze a dostupnost měsíční řady ČSÚ za období prodejů. Pro potřeby tohoto modelu stačí historický archiv počasí. |
| Osobní údaje pro propojení | Zachovat potřebné zdrojové identifikátory a atributy v `CESTUJICI` a `APP_USER` beze změny a zajistit omezený přístup i k `PODNET_CESTUJICIHO`. | Párování a pseudonymizaci řeší Silver s Governance. Před nasazením ověřit klasifikaci, dostupnost klíče a přístupy do Bronze i karantény. |

Rozsah sjednoceného modelu Silver II nevyžaduje Golemio ani tabulky `stop_times` a `trips`. Otázku 9 proto tento model nepokrývá. Případný širší projektový požadavek na centrální sběr Golemia z Review 4 zůstává k ověření s vyučujícími a Bronze.

### 14.2 Zdroje podle otázek

| Zdroj | Tabulky nebo data | Otázky | Jak a jak často |
| --- | --- | --- | --- |
| Fabric SQL | všech 9 tabulek | 1, 2, 4–8, 11, 14, 15, 16 | jednou, plné načtení |
| Azure SQL | `TICKET_SALE` | 1, 3, 4, 10, 11, 12, 14, 15 | 2× za kurz; velké tabulky jen v přiděleném termínu, lze po částech |
| Azure SQL | `APP_USER`, `APP_SESSION`, `APP_EVENT`, `APP_CAMPAIGN`, `APP_STORE_REVIEW` | 11, 12, 13, 14, 15 | 2× za kurz |
| GTFS | `agency`, `routes`, `route_sub_agencies`, `stops` | 1, 2, 7, 16 | statický soubor; počet stažení podle standardu Bronze, každé s datem stažení |
| Seznam zastávek PID | uzly, pásma, souřadnice, linky | 2, 7 | 2× spolu s GTFS, Silver používá nejnovější snímek |
| opendata.praha.eu | hranice MČ (GeoJSON) | 2 | jednorázově |
| Open-Meteo | hodinové počasí, historický archiv | 3 | jednorázově, v UTC |
| Nager.Date | svátky | 4 | jednorázově |
| ČSÚ | návštěvnost ubytování (měsíčně, všechna území; Prahu vybírá Silver) | 4 | jednorázově |

## 15. Ověření a otevřená rozhodnutí

### 15.1 Ověření před nasazením

| Kontrola | Podmínka |
| --- | --- |
| Zrno a reprodukovatelnost | Každá tabulka má unikátní klíč podle katalogu. Opakované zpracování stejné dávky zachová počty řádků a verzí. |
| HMAC a časové vazby | Stejný zdrojový identifikátor vytvoří na obou stranách vazby stejný klíč. Časový JOIN vrátí nejvýše jednu verzi. |
| Mezidoménové vazby | Počet prodejů ani kontrol se připojením mapy nezvýší. Připojení vymáhání nezmění součet plateb ani vratek. |
| Karanténa a přístupy | DQ výsledek je dohledatelný podle běhu. Účet analytika čte povolené tabulky Silver a přístup ke karanténě je omezený po tabulkách. |

### 15.2 Otevřené body

| Bod k ověření | Co doložit nebo potvrdit | Dopad |
| --- | --- | --- |
| Časová zóna Azure SQL | Potvrdit zónu s vlastníkem zdroje nebo proti událostem se spolehlivě známým časem. Po ověření doplnit `meta.sources` a přepočítat dotčené oblasti. | Hodinové spoje s počasím či kontrolami a stav jízdenky při kontrole (zejména Q1, Q3, Q11 a Q15). |
| Konečný stav vymáhání | Potvrdit kombinace kroku a stavu i dostupnost plateb po předání právníkovi. Profilovaný stav exekuce je `OPEN`. | Nevymahatelné pohledávky a výtěžnost podle cesty vymáhání (Q5). |
| Storna a vratky | Potvrdit události, které dokládají účinný okamžik a dokončení vratky. | Při nejistotě se v Q11 použije kategorie „neznámý stav“. |
| Druhá dávka Azure SQL a GTFS | U Azure SQL ověřit zachování prvního zápisu a obou dávek. U GTFS ověřit stabilitu ID a pokrytí map. | Pozorované stavy prodeje, profil účtu a platné dopravní vazby. |
| Schémata, přístupy a šablony | Ověřit připravenost schémat Lakehouse, oprávnění po tabulkách karantény a přístup pipeline ke klíči v jednotlivých prostředích. Promítnout pravidla SCD2 do společných šablon. | Shoda standardu, katalogu, přístupů a implementace squadů. |
| Širší využití Golemia | U vyučujících a Bronze ověřit případný požadavek na centrální sběr mimo rozsah Silver II. | Původní Q9 závisí na dostupnosti údajů o skutečných zpožděních. |

### 15.3 Odpovědnost za ověření

| Odpovídá | Co ověřit před nasazením nebo zveřejněním výsledku |
| --- | --- |
| Bronze + S2 | Zachovat obě plné dávky `APP_USER` a dostupné verze `TICKET_SALE` s ID a časem dávky. Potvrdit zdrojovou zónu Azure SQL a význam časů zápisu a změny. |
| Bronze + S3 | Zachovat datum obou snímků GTFS. Ověřit vazbu 109 doložených názvů na uzly PID, pokrytí GTFS po změně jízdních řádů a dostupnost hranic MČ a měsíční řady ČSÚ. |
| S1 + S4 | Potvrdit konečný stav vymáhání a dostupnost plateb po předání, jmenovatel výtěžnosti, dopad částečných reklamací a hranici pro posouzení lhůty reklamace. |
| S2 + S4 | Potvrdit význam událostí storna a vratky, délku hledaného období pro Q11 a pravidla pro případy, kdy je účet evidován až po kontrole. |
| S3 + S4 | Pro průkaznost hotspotu stanovit minimální počet prodejů v hodnocené skupině. |
| Vedení Silver guildy | Ověřit všech pět core cest. Stejné testovací ID musí dát stejný HMAC na obou stranách vazby. Časové spojení musí vrátit nejvýše jednu verzi. Po přidání mapování se počet prodejů a kontrol nesmí zvýšit a víc kroků vymáhání nesmí změnit součet plateb ani vratek. |

## 16. Podklady

Podklady jsou v repozitáři guildy Silver [leonidfilippov/dpp-silver-standard](https://github.com/leonidfilippov/dpp-silver-standard). Odkazy míří na pevný commit, ze kterého tento dokument vychází.

| Dokument | Použití |
| --- | --- |
| [Review 4](https://github.com/leonidfilippov/dpp-silver-standard/blob/f1657f86553d1a276e4af87f96d6729cf4a1b9ef/Podklady%20a%20materialy/Guildy_a_squady_review4.pdf) a [projektové zadání](https://github.com/leonidfilippov/dpp-silver-standard/blob/f1657f86553d1a276e4af87f96d6729cf4a1b9ef/Podklady%20a%20materialy/Zadani_projektu_v4.docx) | Rozsah projektu, harmonogram ingestu a požadavky lektorů. |
| [Fyzické schéma Fabric SQL](https://github.com/leonidfilippov/dpp-silver-standard/blob/f1657f86553d1a276e4af87f96d6729cf4a1b9ef/Podklady%20a%20materialy/source_database_schema.md) | Zdrojové tabulky, klíče a deklarované cizí klíče. |
| [Soubor business otázek](https://github.com/leonidfilippov/dpp-silver-standard/blob/f1657f86553d1a276e4af87f96d6729cf4a1b9ef/05-business-otazky-final.md) | Znění otázek, rozšíření guildy Silver a původní požadavky na Bronze (Milník 4). |
| [Výstupy squadů z Milníku 3](https://github.com/leonidfilippov/dpp-silver-standard/tree/f1657f86553d1a276e4af87f96d6729cf4a1b9ef/V%C3%BDstupy%20anal%C3%BDzy/Milnik3) | Doménové návrhy modelu a business definice Squadu 4. |
| [Otevřené body z výstupů Milníku 3](https://github.com/leonidfilippov/dpp-silver-standard/blob/f1657f86553d1a276e4af87f96d6729cf4a1b9ef/Otev%C5%99en%C3%A9%20body%20z%20v%C3%BDstup%C5%AF%20-%20miln%C3%ADk3.md) | Omezení dat a připomínky squadů před sjednocením modelu. |
| [Výstupy z Milníku 2](https://github.com/leonidfilippov/dpp-silver-standard/tree/f1657f86553d1a276e4af87f96d6729cf4a1b9ef/V%C3%BDstupy%20anal%C3%BDzy/Milnik2) | Srovnání datových modelů a zjištění z profilování Bronze. |
| [Harmonogram](https://github.com/leonidfilippov/dpp-silver-standard/blob/f1657f86553d1a276e4af87f96d6729cf4a1b9ef/harmonogram.md) | Milníky a termíny guildy a squadů. |
| [Issue #5](https://github.com/leonidfilippov/dpp-silver-standard/issues/5) a [připomínky squadů #4](https://github.com/leonidfilippov/dpp-silver-standard/issues/4) | Zadání revize a zveřejnění. Umístění karantény vychází z publikované konvence Git guildy. [Dřívější návrh k umístění karantény](https://github.com/leonidfilippov/dpp-silver-standard/issues/5#issuecomment-7439880236) |
| [Standard Silver v0.1](https://github.com/leonidfilippov/dpp-silver-standard/blob/24ad16982fcaade2e1defe5802d5ff68f408caee/01-definice-standardu.md) | Archivní návrh před V2. |
