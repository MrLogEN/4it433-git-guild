# Standard vrstvy Silver

| Údaj | Hodnota |
| --- | --- |
| Projekt | Pražská doprava v MS Fabric · 4IT433 |
| Verze | 2.0 · Milník 5 / Silver II |
| Datum revize | 13. 12. 2026 |
| Stav | K revizi před schválením a zveřejněním |

## Obsah

1. [Rozsah a model](#1-rozsah-a-model)
2. [Pojmenování](#2-pojmenování)
3. [Datové typy, časy a formáty](#3-datové-typy-časy-a-formáty)
4. [Klíče, deduplikace a číselníky](#4-klíče-deduplikace-a-číselníky)
5. [Kvalita dat a karanténa](#5-kvalita-dat-a-karanténa)
6. [Historizace](#6-historizace)
7. [Pseudonymizace a ochrana osobních údajů](#7-pseudonymizace-a-ochrana-osobních-údajů)
8. [Ověření a otevřená rozhodnutí](#8-ověření-a-otevřená-rozhodnutí)
9. [Podklady a navazující dokumentace](#9-podklady-a-navazující-dokumentace)

## 1. Rozsah a model

### 1.1 Působnost

Standard stanoví pravidla pro implementaci vrstvy Silver v týmech projektu DPP. Silver z ověřených vstupů Bronze vytváří typově správné, deduplikované a propojené tabulky pro analýzu.

Silver II pokrývá 15 business otázek. Jako core jsou v katalogu označeny otázky **1, 5, 6, 8 a 11**. Používají se interní zdroje, statická data GTFS a PID a další vstupy uvedené v katalogu. Golemio a původní otázka 9 jsou mimo rozsah Silver II. [Pokrytí business otázek](06-datovy-model-silver.md#5-pokrytí-business-otázek)

### 1.2 Datový model

- Datové tabulky musí odpovídat sjednocenému modelu ve 3NF. Zrno a klíč každé tabulky určuje Silver Table Catalog.
- Pokud výpočet spojuje nezávislé vztahy, například platby a vratky k pohledávce, každá větev se musí nejprve agregovat na společné zrno. Opakované business výpočty mohou být ve sdíleném dotazu nebo standardním pohledu SQL endpointu.

[Sjednocený relační model](06-datovy-model-silver.md#2-detailní-jednotný-relační-model) · [Silver Table Catalog](06-datovy-model-silver.md#3-silver-table-catalog)

### 1.3 Zpracování a kapacita

- Silver musí být reprodukovatelná z ověřených dávek Bronze. Před zpracováním se v `meta.run_log` ověří dokončení běhů a dostupnost vstupů. Stejná data a konfigurace musí vést ke stejnému výsledku.
- Transformace musí běžet v Python noteboocích s Polars nebo DuckDB a zápisem přes Delta Lake. Tým musí dodržet limit 5 % denní kapacity. Spark a Materialized Lake Views jsou zakázané.

[Review 4](Podklady%20a%20materialy/Guildy_a_squady_review4.pdf) · [Projektové zadání](Podklady%20a%20materialy/Zadani_projektu_v4.docx)

## 2. Pojmenování

### 2.1 Schémata a tabulky

Používají se schémata `bronze`, `silver` a `meta`. Názvy musí být v `snake_case` a bez diakritiky. Převzatá entita zachovává název zdrojové tabulky v malých písmenech, pokud katalog neurčuje odvozenou entitu.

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

Karanténa se umisťuje do schématu cílové tabulky. [Konvence pojmenování Git guildy](https://github.com/MrLogEN/4it433-git-guild/blob/main/standards/pojmenovani_tabulek.md#tabulky) · [Review 4, strana 10](Podklady%20a%20materialy/Guildy_a_squady_review4.pdf#page=10)

### 2.2 Sloupce a vazby

| Účel | Konvence | Příklad |
| --- | --- | --- |
| Klíč | `_sk` pro technický klíč, `_id` pro business identifikátor, `_key` pro pseudonym | `payment_sk`, `payment_id`, `passenger_key` |
| Odvozená hodnota | `_at` pro okamžik v UTC, `_date` pro datum, `_amount` pro částku | `payment_at`, `due_date`, `payment_amount` |
| Příznak | `is_` nebo `has_` | `is_outside_validity` |
| Původní hodnota po mapování | `_raw` podle klasifikace sloupce | `channel_raw` |

Cizí klíč musí mít stejný název jako klíč v cílové tabulce. Vazba na složený klíč musí používat všechny jeho části. Transformace musí dokumentovat přejmenování zdrojových sloupců použitých jako cílové klíče nebo jako okamžiky v UTC. [Konvence pojmenování sloupců](https://github.com/MrLogEN/4it433-git-guild/blob/main/standards/pojmenovani_tabulek.md#sloupce)

### 2.3 Technické údaje a původ dat

| Údaj | Význam |
| --- | --- |
| `_source` | Hlavní zdroj vstupního záznamu. |
| `_run_id` | Identifikátor vstupního běhu Bronze pro hlavní zdroj. |
| `_ingested_at` | Čas načtení hlavního vstupu do Bronze v UTC. |
| `_dq_issues` | Kódy méně závažných porušení. Hodnota `NULL` značí řádek bez nálezu. |
| `_valid_from`, `_valid_to` | Interval platnosti verze SCD2 podle [kapitoly 6](#6-historizace). |
| `_is_current` | Příznak aktuální verze SCD2. Platí `_is_current = (_valid_to IS NULL)`, soulad hlídá pravidlo `hist_current_flag_mismatch`. [Review 4, strana 9](Podklady%20a%20materialy/Guildy_a_squady_review4.pdf#page=9) |
| `_tz_verified` | Příznak ověření časové zóny u zdrojů s nejistou interpretací času. |
| `run_id` v `meta.run_log`, `meta.dq_results` a `meta.dq_issue` | Identifikátor běhu, který provedl zápis nebo kontrolu. |

Tabulky `meta.run_log` a `meta.sources` jsou společné s Bronze a jejich strukturu určuje [standard Bronze](https://github.com/MrLogEN/4it433-git-guild/blob/main/standards/bronze.md). Silver do nich zapisuje podle stejných pravidel.

U odvozené tabulky se musí zdokumentovat hlavní vstup. Log transformačního běhu musí zachytit identifikátory všech použitých vstupních dávek.

## 3. Datové typy, časy a formáty

### 3.1 Typy a normalizace hodnot

| Údaj | Pravidlo |
| --- | --- |
| Okamžik | Ukládá se jako Delta `timestamp` v UTC. Pro analýzy po dnech a hodinách se odvozují `_local_date` a `_local_hour` v `Europe/Prague`. |
| Kalendářní datum | Ukládá se jako `date` v místním kalendáři. Podle místního data se posuzuje splatnost, tarifní lhůta, svátek a platnost oprávnění revizora. |
| Částka | Ukládá se jako `decimal(18,2)` s doloženou měnou. Pokud zdroj měnu neuvádí a hodnoty jsou doloženě v CZK, do řádku se doplní CZK a výchozí měna se zapíše do datového slovníku. |
| Text a kód | Okrajové mezery se oříznou. Prázdný text se mapuje na `NULL`. Zdrojová ID se uchovávají v původním formátu včetně úvodních nul. Výjimkou je normalizované číslo linky podle modelu. |
| Boolean | `A`, `Y`, `1` a `true` se mapují na `true`. `N`, `0` a `false` se mapují na `false`. Ostatní hodnoty vyhodnotí pravidlo `bool_unknown`. |
| Čas načtení | `_ingested_at` z Bronze se převádí z ISO 8601 na UTC timestamp. Pro starší dávku se použije původní `_loaded_at` podle vstupního kontraktu. |

### 3.2 Převod času podle zdroje

| Zdroj | Pravidlo |
| --- | --- |
| Fabric SQL | Podle profilace se časy bez uvedené zóny vykládají v `Europe/Prague`. Okamžik kontroly se sestaví z `INSPECTION_DATE` a `INSPECTION_TIME`. Pokud má načtený čas technické datum 1970, použije se jeho časová složka a ověří se skutečné datum kontroly. |
| Azure SQL | V `meta.sources` se eviduje `source_timezone` a stav ověření. Do potvrzení zóny se musí zachovat původní hodnota. Při pracovním převodu se nastaví `_tz_verified = false`. Časově citlivý výsledek se podle dopadu vykáže jako nejistý nebo nevyhodnotitelný. [Podmínka ověření](#82-otevřené-body) |
| Open-Meteo | Hodinové pozorování se spojuje přes UTC hodinu a určený měřicí bod. Zóna musí být doložena parametrem nebo kontraktem požadavku. Chybějící doložení se eviduje v DQ. |
| GTFS a PID | Uchovává se datum pozorovaného snímku. Provozní data zůstávají místními daty. Rozsah modelu Silver II vychází ze statických snímků linek, zastávek a dopravců. Soubory `stop_times` a `trips` ani tabulka `silver_stop_passage` do tohoto modelu nespadají. |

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

[Detailní relační model a podmínky vazeb](06-datovy-model-silver.md#2-detailní-jednotný-relační-model)

## 5. Kvalita dat a karanténa

### 5.1 Povinné kontroly kvality

Před zápisem se musí u každé tabulky ověřit unikátnost klíče, povinné hodnoty, typy, rozhodné vazby, hodnoty číselníků a očekávaný objem dávky. Každé aktivní pravidlo musí mít jednoznačný kód v `snake_case`, cílovou tabulku, podmínku, závažnost, reakci a odpovědnou doménu. Opravy a prahy bez doloženého podkladu zůstávají k ověření. [Kontroly jednotlivých tabulek](06-datovy-model-silver.md#3-silver-table-catalog) · [Registr pravidel DQ](07-dq-pravidla.md)

### 5.2 Reakce při porušení pravidla

| Situace nebo pravidlo | Reakce |
| --- | --- |
| Chybějící klíč nebo nepřevoditelná povinná hodnota | Řádek se přesune do karantény cílové tabulky a uloží se výsledek kontroly. |
| Vadná nepovinná hodnota, `bool_unknown` nebo `ref_unknown` | Cílová hodnota je `NULL` a zapíše se DQ varování. Původní hodnota se uchovává podle klasifikace. |
| `orphan_fk`, kontrola mimo platnost revizora nebo `dup_tiebreak` | Použitelný řádek zůstane v Silver s varováním. Potvrzené vazby se ve výpočtu vyhodnocují samostatně. |
| `hist_overlap` nebo více otevřených verzí | Použití dotčené časové vazby se pozastaví do opravy intervalů. |
| `volume_anomaly` | Zápis dotčené tabulky se zastaví a selhání se zaznamená v logu. Práh musí vycházet z očekávané dávky. |
| Neobvyklá cena jízdenky | Zapíše se DQ nález. Automatickou změnu částky lze provést až po doložení jednotky a pravidla. |
| Nesoulad předepsané částky se zůstatkem pohledávky | Ověří se platby a výsledek reklamace. Doložené snížení po uznané reklamaci je očekávaný obchodní stav. |

### 5.3 Evidence pravidel a výsledků

| Výstup | Zrno a povinný obsah |
| --- | --- |
| `meta.dq_rule` | Jedno pravidlo včetně podmínky, závažnosti a reakce. |
| `meta.dq_results` | Běh × tabulka × pravidlo. Počty vyhodnocení a selhání, čas kontroly a `run_id` Silver. |
| `meta.dq_issue` | Běh × pravidlo × zdrojová tabulka × klíč řádku × verze. Detail pro otázku 14 s odkazem na konkrétní dávku nebo karanténu. |

Logy a výsledky DQ obsahují kódy, počty a povolené technické klíče. Při vyhodnocení otázky 14 se samostatně vykazuje počet nálezů, dotčených řádků a dotčených částek.

### 5.4 Zápis do karantény a přístup

- Vyřazené řádky se zapisují do `silver.quarantine_<tabulka>` ve schématu cílové tabulky. Záznam musí obsahovat identitu řádku, verzi, běh, důvod vyřazení a odkaz na zdroj pro opakované zpracování.
- Přístup se omezuje jednotlivě na každé tabulce karantény stejně jako u původních hodnot v Bronze. Před předáním se účtem analytika ověří přístup k povolené tabulce Silver a odepření přístupu ke karanténě.

[Pravidla Governance pro přístupy](https://github.com/MrLogEN/4it433-git-guild/blob/main/standards/governance.md#kdo-vidí-co)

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
| Seznam zastávek PID | Použít jeden doložený snímek ke konkrétnímu datu. Uzel a nástupiště mají vlastní zrno. |
| `APP_USER` | Dvě plné dávky umožňují odvodit verze profilu od okamžiku pozorované změny. Pokrytí historického profilu závisí na úplnosti obou dávek. |
| `TICKET_SALE` a `APP_EVENT` | Prodej má pozorování po dávkách. Událost aplikace má vlastní doložený čas. Mezistav mezi dávkami se vykazuje pouze, pokud jej dokládá událost. |

## 7. Pseudonymizace a ochrana osobních údajů

### 7.1 Klasifikace a zpracování sloupců

Kontroly DQ vyžadující původní hodnoty a párování identit probíhají nad Bronze s omezeným přístupem. Přenos do analytické vrstvy se řídí YAML klasifikací a schválenou metodou zpracování sloupce. Stabilní osobní identifikátory, včetně `PERSON_SK` a `PERSON_CRM_ID`, zůstávají v původní podobě v omezeném prostoru. Datum narození se zobecňuje na rok. Volný text se z analytické tabulky vynechá nebo se z něj bezpečně odvodí potřebný údaj. [Klasifikace Governance](https://github.com/MrLogEN/4it433-git-guild/blob/main/standards/governance.md#1-klasifikace-sloupců)

### 7.2 Pseudonymizace HMAC

| Výstupní klíč | Doména | Vstup a normalizace |
| --- | --- | --- |
| `passenger_key` | `passenger` | `CESTUJICI.PERSON_SK` a odkazující `PREPRAVNI_KONTROLA.PERSON_ID`. Celočíselný vstup se převádí na desetinný řetězec bez úvodních nul. |
| `app_user_key` | `app_user` | `APP_USER_ID` v textovém formátu. Oříznou se okrajové mezery a zachová se velikost písmen. Před nasazením se musí ověřit jednoznačnost po normalizaci. |

Vstupem HMAC-SHA256 je zpráva v UTF-8 bez BOM serializovaná tímto způsobem.

```python
json.dumps(["v1", domain, value], ensure_ascii=False, separators=(",", ":"))
```

Výstup má 64 malých hexadecimálních znaků. Transformace v jednom squadu používají stejný tajný klíč z Key Vaultu. Chybějící vstup se vykáže jako nález DQ. Změna klíče nebo formátu vyžaduje společný přepočet klíčů i vazeb z Bronze.

### 7.3 Párování účtu a cestujícího

1. Účet se páruje na cestujícího přes `PERSON_CRM_ID`.
2. Pokud CRM ID účtu chybí, může se použít úplná a jednoznačná shoda jména, příjmení a data narození. U jména se sjednotí velikost písmen, diakritika a mezery. Zástupná data narození se vyloučí.
3. Výsledek se zapíše do `silver.map_app_user_to_passenger`. Potvrzená shoda má vyplněný `passenger_key`. U výsledků `ambiguous` a `unmatched` má `passenger_key` hodnotu `NULL`. U jedné osoby je přípustných více účtů.

### 7.4 Přístup a ověření oprávnění

Analytik čte povolené pseudonymizované tabulky. Přístupy k původním osobním údajům v Bronze, ke karanténě a k tajnému klíči se omezují podle Governance. Před zpřístupněním se musí ověřit oprávnění účtem analytika. [Pravidla přístupu Governance](https://github.com/MrLogEN/4it433-git-guild/blob/main/standards/governance.md#kdo-vidí-co)

## 8. Ověření a otevřená rozhodnutí

### 8.1 Ověření před nasazením

| Kontrola | Podmínka |
| --- | --- |
| Zrno a reprodukovatelnost | Každá tabulka má unikátní klíč podle katalogu. Opakované zpracování stejné dávky zachová počty řádků a verzí. |
| HMAC a časové vazby | Stejný zdrojový identifikátor vytvoří na obou stranách vazby stejný klíč. Časový JOIN vrátí nejvýše jednu verzi. |
| Mezidoménové vazby | Počet prodejů ani kontrol se připojením mapy nezvýší. Připojení vymáhání nezmění součet plateb ani vratek. |
| Karanténa a přístupy | DQ výsledek je dohledatelný podle běhu. Účet analytika čte povolené tabulky Silver a přístup ke karanténě je omezený po tabulkách. |

### 8.2 Otevřené body

| Bod k ověření | Co doložit nebo potvrdit | Dopad |
| --- | --- | --- |
| Časová zóna Azure SQL | Potvrdit zónu s vlastníkem zdroje nebo proti událostem se spolehlivě známým časem. Po ověření doplnit `meta.sources` a přepočítat dotčené oblasti. | Hodinové spoje s počasím či kontrolami a stav jízdenky při kontrole (zejména Q1, Q3, Q11 a Q15). |
| Konečný stav vymáhání | Potvrdit kombinace kroku a stavu i dostupnost plateb po předání právníkovi. Profilovaný stav exekuce je `OPEN`. | Nevymahatelné pohledávky a výtěžnost podle cesty vymáhání (Q5). |
| Storna a vratky | Potvrdit události, které dokládají účinný okamžik a dokončení vratky. | Při nejistotě se v Q11 použije kategorie „neznámý stav“. |
| Druhá dávka Azure SQL a GTFS | U Azure SQL ověřit zachování prvního zápisu a obou dávek, vhodnost watermarku a doložení překryvu. U GTFS ověřit stabilitu ID a pokrytí map. | Pozorované stavy prodeje, profil účtu a platné dopravní vazby. |
| Schémata, přístupy a šablony | Ověřit připravenost schémat Lakehouse, oprávnění po tabulkách karantény, klasifikaci identifikátorů revizorů a přístup pipeline ke klíči v jednotlivých prostředích. Promítnout pravidla SCD2 do společných šablon. | Shoda standardu, katalogu, přístupů a implementace squadů. |
| Širší využití Golemia | U vyučujících a Bronze ověřit případný požadavek na centrální sběr mimo rozsah Silver II. | Původní Q9 závisí na dostupnosti údajů o skutečných zpožděních. |

## 9. Podklady a navazující dokumentace

| Dokument | Použití |
| --- | --- |
| [Sjednocený relační model](06-datovy-model-silver.md#2-detailní-jednotný-relační-model) | Entity, klíče, kardinality a spoje mezi doménami. |
| [Silver Table Catalog](06-datovy-model-silver.md#3-silver-table-catalog) | Zrno, zdroje, rozsah core/optional, SCD2 a specifické kontroly kvality. |
| [Registr pravidel DQ](07-dq-pravidla.md) | Kódy pravidel pro `meta.dq_rule`, podmínky, závažnost, reakce a odpovědné domény po tabulkách. |
| [Business definice](06-datovy-model-silver.md#4-business-definice) a [pokrytí otázek](06-datovy-model-silver.md#5-pokrytí-business-otázek) | Význam pojmů, jednotné výpočty a použitelnost podle dostupnosti dat. |
| [Požadavky na Bronze](03-pozadavky-na-bronze.md) a [Bronze v1](https://github.com/MrLogEN/4it433-git-guild/blob/main/standards/bronze.md) | Vstupní kontrakt, harmonogram ingestu a deklarovaný rozsah zdrojů. |
| [Otevřené body z výstupů](Otevřené%20body%20z%20výstupů%20-%20milník3.md) | Omezení dat a připomínky squadů před sjednocením modelu. |
| [Issue #5](https://github.com/leonidfilippov/dpp-silver-standard/issues/5) a [připomínky squadů #4](https://github.com/leonidfilippov/dpp-silver-standard/issues/4) | Zadání revize a zveřejnění. Umístění karantény vychází z publikované konvence Git guildy. [Dřívější návrh k umístění karantény](https://github.com/leonidfilippov/dpp-silver-standard/issues/5#issuecomment-7439880236) |
| [Standard Silver v0.1](https://github.com/leonidfilippov/dpp-silver-standard/blob/24ad16982fcaade2e1defe5802d5ff68f408caee/01-definice-standardu.md) | Archivní návrh před V2. Platnost V2 navazuje na schválení a zveřejnění. |
