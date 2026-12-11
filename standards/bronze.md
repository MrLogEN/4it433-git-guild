# Standard Bronze v1

Gilda Bronze 5. 12. 2026

Standard popisuje, jak týmy načítají zdroje do vrstvy Bronze: odkud, čím, jak často, kam a s jakými technickými sloupci. Pojmenování a technické sloupce řídí [konvence gildy Git, CI/CD a governance](https://github.com/MrLogEN/4it433-git-guild/blob/main/standards/pojmenovani_tabulek.md); tento standard je jen doplňuje pro Bronze. Při rozporu platí konvence gildy Git. Vychází z požadavků gildy Silver.

Co tu není předepsané, je volba týmu a tým ji zapíše do svého README.

---

## 1. Zásady

1. **Bronze = surová pravda.** Data se neopravují, nefiltrují ani nepseudonymizují. Jediná úprava je převod názvů sloupců na malá písmena (kap. 3). Vadné řádky v Bronze zůstávají (business otázka 14).
2. **Každý zdroj se načítá co nejméně často.** Žádný zdroj se nenačítá denně a žádný tým nemá plánovaný denní běh.
3. **Append-only.** Nové načtení se přidá k původním datům a nic nepřepíše. Jedinou výjimkou je jednorázové načtení Fabric SQL do prázdných tabulek.
4. **Každý běh je dohledatelný.** Řádek nese `_run_id` a každý běh má záznam v `meta.run_log`.
5. **Žádné zakázané nástroje:** Spark, Materialized Lake Views, mirroring, shortcut transformations ani Copy job na API ==**nepoužíváme**==.

## 2. Zdroje: co, čím a jak často

| Zdroj                   | Data                                                                                  | Nástroj         | Kolikrát                           | Poznámka                                                                                                                                                                                                                                                                                                                                                               |
| ----------------------- | ------------------------------------------------------------------------------------- | --------------- | ---------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Fabric SQL `SQL_4IT433` | všech 9 tabulek (`dbo`)                                                               | Copy job        | **1×**                             | Po ověřeném načtení už ke zdroji nepřistupovat, ani kvůli profilování. Tým, který už má data v jiném tvaru (např. `dbo.bronze_*`, `_loaded_at`), je převede podle 2.3.                                                                                                                                                                                                 |
| Azure SQL `sqdb4it433`  | TICKET_SALE, APP_USER, APP_SESSION, APP_EVENT, APP_CAMPAIGN, APP_STORE_REVIEW (`src`) | Copy job        | **2×**                             | 1. načtení v přiděleném termínu, 2. ve druhé polovině prosince. Viz 2.1.                                                                                                                                                                                                                                                                                               |
| PID GTFS                | agency, routes, route_sub_agencies, stops                                             | Python notebook | **2× s odstupem** viz. poznámka | 1. stažení před 13.12, druhé stažení po 13.12. (po změně jízdních řádů, které právě 13. 12. probíhají)                                                                                                                                                                                                                                                                 |
| PID seznam zastávek     | zastávky, uzly, pásma, souřadnice                                                     | Python notebook | 1×                                 | Nese `_snapshot_date` jako GTFS. **Stáhnout ve stejný den jako první GTFS z PIDu.**                                                                                                                                                                                                                                                                                                                                      |
| Open-Meteo              | hodinové počasí, historický archiv za 1. 1. – 1. 8. 2026                              | Python notebook | 1×                                 | Parametr `timezone` vynechat, data pak přijdou v UTC. Praha: lat 50.088, lon 14.4208. Proměnné `hourly`: `temperature_2m`, `apparent_temperature`, `precipitation`, `rain`, `snowfall`, `snow_depth`, `weather_code`, `wind_speed_10m`, `is_day`. Odchylka od slidů (archiv + denně): prodejní data končí 1. 8. 2026 a Silver denní počasí k žádné otázce nepotřebuje. |
| Nager.Date              | státní svátky CZ 2026 a 2027                                                          | Python notebook | 1×                                 | Oba roky v jednom běhu.                                                                                                                                                                                                                                                                                                                                                |
| ČSÚ                     | návštěvnost ubytovacích zařízení v Praze, měsíčně                                     | Python notebook | 1×                                 |                                                                                                                                                                                                                                                                                                                                                                        |
| opendata.praha.eu       | hranice městských částí (GeoJSON)                                                     | Python notebook | 1×                                 |                                                                                                                                                                                                                                                                                                                                                                        |

**Každý zdroj má vlastní notebook** (`nb_ingest_<zdroj>`, kap. 3). Zdroje mají různou frekvenci a Bronze jen přidává řádky: společný notebook by při druhém stažení GTFS znovu načetl i ostatní zdroje a vytvořil duplicity. Společné funkce jsou v `nb_common`.

**Mimo rozsah Bronze:**
- **Golemio** (polohy, odjezdy, mimořádnosti) a **RSS mimořádností** jsou z práce vyřazeny.
- GTFS `stop_times`, `trips` a `calendar`: Silver je nepotřebuje a jejich převod je nejdražší. ZIP zůstává ve Files.
- Roční statistiky PID.

### 2.1 Azure SQL: dvě načtení

- **1. načtení:** plné. Velké tabulky APP_EVENT a TICKET_SALE jen v přiděleném termínu a nikdy během výuky. Smí se načíst po částech (např. po měsících), každá část jen jednou.
- **Watermark:** po 1. načtení se u velkých tabulek zapíše do `meta.run_log.watermark_to` nejvyšší načtený čas (TICKET_SALE `UPDATED_AT`, aplikační data čas události nebo relace). Počítá se nad řádky v Bronze s daným `_run_id`, ne dotazem na zdroj.
- **2. načtení:** malé tabulky celé znovu. Velké tabulky jen přírůstek: řádky s časem ≥ `watermark_to` z 1. načtení **mínus 3 dny**. Překryv zachytí pozdě dorážející záznamy, jak požaduje Silver. Hodnotu tým přečte z `meta.run_log` a vloží do dotazu Copy jobu. Po 2. načtení se `watermark_to` zapíše znovu.
- Obě načtení se zapisují **append** s vlastním `_run_id`. Změněné řádky tak v Bronze zůstanou ve dvou verzích, což Silver potřebuje kvůli stornům (otázka 10). Duplicity podle klíče řeší Silver.

### 2.2 GTFS: dva snímky

- ZIP se uloží do Files a z něj se do tabulek načtou jen agency, routes, route_sub_agencies a stops.
- Každý řádek nese `_snapshot_date` = datum stažení. Podle něj Silver pozná novější verzi a postaví SCD2.

### 2.3 Fabric SQL: převod už načtených tabulek

Týká se týmů, které mají Fabric SQL načtené v jiném tvaru (`dbo.bronze_*`, sloupec `_loaded_at`, bez `_source` a `_run_id`). Zdroj se znovu nečte. Jeden notebook (`nb_bronze_migrace`), spuštěný jednou:

1. **Záloha:** stávající tabulky se uloží jako Parquet do `Files/raw/fabric_sql/<YYYY-MM-DD původního načtení>/<tabulka>.parquet`. Záloha ve Files zůstává i po převodu.
2. **Převod:** z každé tabulky vznikne `bronze.<tabulka>`. Data beze změny, technické sloupce: `_source = fabric_sql`, `_ingested_at` = **původní `_loaded_at`** převedený na text ISO 8601 v UTC (říká, kdy data opravdu přišla ze zdroje), `_run_id` = ID převodního běhu. Sloupec `_loaded_at` v nové tabulce není.
3. **Kontrola:** počet řádků každé nové tabulky se porovná se starou a výsledek se zapíše do `meta.run_log` (`rows_source` = stará tabulka, `rows_written` = nová).
4. **Úklid:** staré tabulky v `dbo` se smažou **až po úspěšné kontrole všech tabulek**.

## 3. Pojmenování

Vše podle konvence gildy Git. Tabulka níže jen ukazuje, jak ji Bronze používá.

| Co | Tvar | Příklad |
| --- | --- | --- |
| Lakehouse (se zapnutými schématy) | `lh_team_<číslo>` | `lh_team_14` |
| Copy job | `cj_<zdroj>` | `cj_sql4it433`, `cj_azuresql` |
| Notebook pro soubor nebo API (jeden na zdroj) | `nb_ingest_<zdroj>` | `nb_ingest_gtfs`, `nb_ingest_pid`, `nb_ingest_openmeteo`, `nb_ingest_nager`, `nb_ingest_csu`, `nb_ingest_praha` |
| Ostatní notebooky Bronze | `nb_bronze_<účel>` | `nb_bronze_run_log`, `nb_bronze_migrace` |
| Tabulka z databáze | `bronze.<název_tabulky_ze_zdroje_malými>` | `bronze.cestujici`, `bronze.ticket_sale` |
| Tabulka ze souboru nebo API | `bronze.<zdroj>_<objekt>` | `bronze.gtfs_routes`, `bronze.pid_stops`, `bronze.openmeteo_hourly`, `bronze.nager_holidays`, `bronze.csu_accommodation`, `bronze.praha_districts` |
| Karanténa | v Bronze se nepoužívá (kap. 5) | |
| Metadata | `meta.<tabulka>` | `meta.sources`, `meta.run_log` |
| Surové soubory | `Files/raw/<zdroj>/<YYYY-MM-DD>/<původní_název>` | `Files/raw/gtfs/2026-12-07/PID_GTFS.zip` |
| Kódy zdroje (`_source`) | malá písmena | `fabric_sql`, `azure_sql`, `gtfs`, `pid`, `openmeteo`, `nager`, `csu`, `praha` |

- Názvy **sloupců** zůstávají ze zdroje, jen malými písmeny, nic se nepřekládá ani nepřejmenovává (konvence gildy Git). Převod camelCase na snake_case dělá až Silver.
- Pokud soubor má v názvu sloupce znak, který Delta nepovolí (mezera, čárka, závorka…), nahradí se podtržítkem a tým to uvede v README. Tuto výjimku navrhujeme doplnit do konvence gildy Git (kap. 10).
- Fabric SQL a Azure SQL nemají kolizní názvy tabulek, proto se prefix zdroje u databázových tabulek nepoužívá.

## 4. Technické sloupce

Šablona gildy Git. Všechny časy jsou v UTC.

| Sloupec | Typ | Kde | Obsah |
| --- | --- | --- | --- |
| `_source` | string | všude | kód zdroje (viz kap. 3) |
| `_ingested_at` | string (ISO 8601, UTC) | všude | čas načtení. V notebooku začátek běhu, stejný pro všechny tabulky běhu. U Copy jobu audit sloupec „Data extraction time“. Na timestamp se převádí až v Silver. |
| `_run_id` | string (UUID) | všude | ID běhu. U Copy jobu audit sloupec „Copy job run ID“. U notebooku z pipeline (`@pipeline().RunId`), při ručním spuštění `uuid4()`. |
| `_snapshot_date` | date | GTFS, seznam zastávek PID | datum stažení snímku (slidy vyučující; v konvenci gildy Git zatím chybí, kap. 10) |

`_observed_at` se nepoužívá, protože jediný zdroj, kterého se týkal, bylo Golemio.

Pokud už má existující Bronze tabulka `_ingested_at` typu `timestamp`, před dalším appendem se tento sloupec převede na text ISO 8601 v UTC.

U Copy jobu se technické sloupce přidají jako **audit columns** v nastavení Copy jobu (`_ingested_at` = Data extraction time, `_run_id` = Copy job run ID, `_source` jako konstanta). Co Copy job neumí, doplní hned po načtení notebook (bez nového čtení zdroje).

Neúspěšný ingest, včetně plánovaného běhu, se opakuje jen ručně; automatický retry je vypnutý. Selhání se zapíše do `meta.run_log` se stavem `FAILED`. Před opakováním se ze všech dotčených Bronze tabulek smažou řádky původního běhu podle `_run_id`, i z tabulek, jejichž zápis skončil úspěšně. Potom se zopakuje celý běh s novým `_run_id`. Původní záznamy v `meta.run_log` zůstanou. U souborů a API se použije datum nového běhu. Viz [ruční postup](../../templates/README.md#ruční-opakování-ingestu).

**Údržba:** po velkém načtení (APP_EVENT, TICKET_SALE) se sloučí malé soubory (`DeltaTable(...).optimize.compact()` v Python notebooku). Jinak údržba není potřeba.

**VACUUM se v Bronze nespouští.** Staré verze Delta tabulek jsou pojistka: chybně přepsanou tabulku jde vrátit přes `restore` na předchozí verzi. U Fabric SQL, které nejde načíst znovu, je to vedle zálohy ve Files jediná cesta zpět. Při 1–2 načteních za kurz zaberou staré verze zanedbatelné místo.

## 5. Obsah dat

| Téma | Pravidlo |
| --- | --- |
| Datové typy | Zůstávají ze zdroje, bez ztrátového převodu. Výjimka: SQL `time` Delta neumí, ukládá se jako text `HH:MM:SS` (`INSPECTION_TIME`, `INCIDENT_TIME`); hodnota se tím neztrácí. Jakoukoli jinou změnu typu tým uvede v README. |
| Časy | Beze změny. Časová zóna zdroje se zapíše do `meta.sources.source_timezone` (Fabric SQL: Europe/Prague podle profilování squadu T1; Azure SQL: k ověření). Převod na UTC dělá Silver. |
| Klíče | Zůstávají oba, `*_sk` i `*_id`. Vazby ve zdroji vedou přes `*_sk`. |
| Osobní údaje | Beze změny, pseudonymizuje až Silver (potřebuje původní hodnoty). Přístup ke schématu `bronze` omezuje gilda Git a governance. |
| Vnořený JSON | Ukládá se tak, jak přišel. Jednoduchá pole se smí rozbalit do sloupců, vnořené objekty zůstávají jako struktura. |
| Karanténa | V Bronze není. Vzniká až v Silveru podle DQ pravidel. Chybu parsování opraví opětovné zpracování souboru z Files. |
| Schema drift | Nový sloupec ve zdroji se přidá (notebook: `write_deltalake(..., mode="append", schema_mode="merge")`) a v logu se nastaví `schema_changed = true`. U Copy jobu zkontrolovat mapování před 2. načtením Azure SQL. |

## 6. Metadata

Jen dvě tabulky.

### `meta.sources`: jeden řádek na zdrojovou tabulku nebo soubor

| Sloupec | Příklad |
| --- | --- |
| `source_id` | `azure_sql.ticket_sale` |
| `source` | `azure_sql` (= `_source`) |
| `source_object` | `src.TICKET_SALE` nebo URL |
| `target_table` | `bronze.ticket_sale` |
| `load_type` | `once` / `twice` / `snapshot` |
| `key_columns` | `TICKET_SALE_SK` |
| `source_timezone` | `Europe/Prague`, `UTC` |
| `raw_path` | `Files/raw/gtfs/` (jen soubory a API) |
| `license_url` | odkaz na licenci (jen externí zdroje) |

Tokeny, hesla ani připojovací řetězce do `meta.sources` nepatří. Používají se Fabric connections nebo Key Vault.

### `meta.run_log`: jeden řádek na tabulku a běh

| Sloupec | Příklad |
| --- | --- |
| `run_id` | `3f2a9c1e-7b4d-4e0a-9c55-1d2e8f6a0b31` |
| `source_id` | `azure_sql.ticket_sale` |
| `target_table` | `bronze.ticket_sale` |
| `started_at`, `finished_at` | `2026-12-08 05:10:00`, `2026-12-08 05:14:12` (UTC) |
| `status` | `SUCCESS` / `WARNING` / `FAILED` |
| `rows_source` | 1 004 213 |
| `rows_written` | 1 004 213 |
| `schema_changed` | `false` |
| `raw_file_path` | `Files/raw/gtfs/2026-12-07/PID_GTFS.zip` |
| `watermark_to` | `2026-08-01 23:59:59` (jen velké tabulky Azure SQL, jinak NULL) |
| `error` | text chyby nebo NULL |

**Kontrola počtů:** `rows_source` se nečte novým dotazem na zdroj, ale bere se:
- u Copy jobu z výstupu běhu (`rowsRead`),
- u souborů a API z počtu záznamů v uloženém souboru.

`rows_written` = počet řádků v Bronze s daným `_run_id`. Když se počty liší, `status = WARNING`.

U Copy jobu nemusí log vznikat automaticky: tým po běhu spustí krátký notebook, který zapíše řádek do `meta.run_log`. `rows_source` převezme z výsledku běhu Copy jobu (Rows read), `rows_written` a `watermark_to` spočítá v Bronze. Při 1–2 načteních za kurz se automatizace nevyplatí.

## 7. Notebooky pro soubory a API

Jeden notebook na zdroj (kap. 2). Kostru notebooku vlastní gilda Git. Bronze od ní potřebuje tyto kroky:

1. **Parametry:** `run_id`, `run_date`.
2. **Stažení:** soubor nebo odpověď API se nejdřív uloží beze změny do `Files/raw/...`. Pokud soubor pro daný den už existuje, znovu se nestahuje.
3. **Zápis:** funkce `write_bronze(df, target_table, source, run_id, ingested_at)` přidá technické sloupce a zapíše append.
4. **Log:** funkce `log_run(...)` zapíše řádek do `meta.run_log`. Volá se ve `finally`, aby se zapsal i neúspěšný běh.

Žádné smyčky s čekáním, žádný průběžný sběr. Po práci zastavit session.

## 8. Co tým zapisuje do svého README

- Kdy proběhla jednotlivá načtení (datum, `_run_id`) a výsledek kontroly počtů.
- Rozdělení velkých tabulek Azure SQL na části, pokud ho tým použil.
- Licence a odkazy externích zdrojů.
- Každou odchylku od tohoto standardu a její důvod. **Odchylka bez důvodu je chyba.**

## 9. Licence zdrojů

| Zdroj | Licence a podmínky |
| --- | --- |
| PID GTFS, seznam zastávek | https://pid.cz/o-systemu/opendata/ |
| Open-Meteo | https://open-meteo.com/en/licence |
| Nager.Date | https://github.com/nager/Nager.Date/blob/main/LICENSE |
| ČSÚ | https://csu.gov.cz/podminky_pro_vyuzivani_a_dalsi_zverejnovani_statistickych_udaju_csu |
| opendata.praha.eu | https://opendata.praha.eu |
