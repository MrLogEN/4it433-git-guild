# Standard Bronze v3

Gilda Bronze 15. 12. 2026

Standard popisuje, jak týmy načítají zdroje do vrstvy Bronze: odkud, čím, jak často, kam a s jakými technickými sloupci. Pojmenování a technické sloupce řídí [konvence gildy Git, CI/CD a governance](https://github.com/MrLogEN/4it433-git-guild/blob/main/standards/pojmenovani_tabulek.md); tento standard je jen doplňuje pro Bronze. Při rozporu platí konvence gildy Git. Vychází z požadavků gildy Silver.

Co tu není předepsané, je volba týmu a tým ji zapíše do svého README.

---

## 1. Zásady

1. **Bronze = surová pravda.** Data se neopravují, nefiltrují ani nepseudonymizují. Jediná úprava je převod názvů sloupců na malá písmena (kap. 3). Vadné řádky v Bronze zůstávají (business otázka 14).
2. **Každý zdroj se načítá co nejméně často.** Žádný zdroj se nenačítá denně a žádný tým nemá plánovaný denní běh.
3. **Append-only.** Nové načtení se přidá k původním datům a nic nepřepíše. Jedinou výjimkou je jednorázové načtení Fabric SQL do prázdných tabulek.
4. **Každý běh je dohledatelný.** Řádek nese `_run_id` a každý běh má záznam v `meta.run_log`.
5. **Žádné zakázané nástroje:** Spark, Materialized Lake Views, mirroring, shortcut transformations ani Copy job na API **nepoužíváme**.

## 2. Zdroje: co, čím a jak často

| Zdroj                   | Data                                                                                  | Nástroj         | Kolikrát                           | Poznámka                                                                                                                                                                                                                                                                                                                                                               |
| ----------------------- | ------------------------------------------------------------------------------------- | --------------- | ---------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Fabric SQL `SQL_4IT433` | všech 9 tabulek (`dbo`)                                                               | Python notebook nebo Copy job | **1×**                             | Po ověřeném načtení už ke zdroji nepřistupovat, ani kvůli profilování. Tým, který už má data v jiném tvaru (např. `dbo.bronze_*`, `_loaded_at`), je převede podle 2.3.                                                                                                                                                                                                 |
| Azure SQL `sqdb4it433`  | TICKET_SALE, APP_USER, APP_SESSION, APP_EVENT, APP_CAMPAIGN, APP_STORE_REVIEW (`src`) | Python notebook nebo Copy job | **2×**                             | 1. načtení v přiděleném termínu, 2. ve druhé polovině prosince. Viz 2.1.                                                                                                                                                                                                                                                                                               |
| PID GTFS                | agency, routes, route_sub_agencies, stops                                             | Python notebook | **2× s odstupem** viz. poznámka    | 1. stažení před 13.12, druhé stažení po 13.12. (po změně jízdních řádů, které právě 13. 12. probíhají)                                                                                                                                                                                                                                                                 |
| PID seznam zastávek     | zastávky, uzly, pásma, souřadnice                                                     | Python notebook | **2×**                             | Nese `_snapshot_date` jako GTFS, ze dvou snímků Silver staví SCD2.                                                                                                                                                                                                                                                                                                     |
| Open-Meteo              | hodinové počasí, historický archiv za 1. 1. – 1. 8. 2026                              | Python notebook | 1×                                 | Parametr `timezone` vynechat, data pak přijdou v UTC. Praha: lat 50.088, lon 14.4208. Proměnné `hourly`: `temperature_2m`, `apparent_temperature`, `precipitation`, `rain`, `snowfall`, `snow_depth`, `weather_code`, `wind_speed_10m`, `is_day`. Odchylka od slidů (archiv + denně): prodejní data končí 1. 8. 2026 a Silver denní počasí k žádné otázce nepotřebuje. |
| Nager.Date              | státní svátky CZ 2026 a 2027                                                          | Python notebook | 1×                                 | Oba roky v jednom běhu.                                                                                                                                                                                                                                                                                                                                                |
| ČSÚ                     | návštěvnost hromadných ubytovacích zařízení, měsíčně (sada CRU02M, všechna území)     | Python notebook | 1×                                 | Prahu vybírá až Silver (Bronze nefiltruje). Sloupec `REZIDENCE` (kód země) se ukládá jako `rezidence_id`, viz kap. 3. |
| opendata.praha.eu       | hranice městských částí (GeoJSON)                                                     | Python notebook | 1×                                 |                                                                                                                                                                                                                                                                                                                                                                        |

**Každý zdroj má vlastní notebook** `nb_ingest_<zdroj>` (šablona gildy Git) jen s URL a nastavením zdroje. Stažení, zápis, `meta.run_log` a ošetření chyb jsou jednou v `nb_common`. **Soubory a API se spouštějí jedním během:** `nb_bronze_load` zpracuje zdroje z parametru `sources` postupně v jedné relaci (šetření kapacity podle vyučujících). Pipeline `pl_bronze_snimky` načte GTFS a seznam zastávek PID ve stejný den, `pl_bronze_jednorazove` ostatní zdroje, takže druhé stažení GTFS se ostatních zdrojů nedotkne.

**SQL zdroje** (Fabric SQL, Azure SQL) tým načte buď Copy jobem (log zapíše `nb_bronze_run_log`, kap. 6), nebo notebookem `nb_ingest_azure_sql` / `nb_ingest_fabric_sql`. Volbu zapíše do README. Notebook čte po dávkách a vybrané tabulky (`source_tables`). Copy job má v mapování názvy sloupců malými písmeny (kap. 3). Velké tabulky (APP_EVENT, TICKET_SALE) se v obou případech načítají po částech, každá část jen jednou.

**Mimo rozsah Bronze:**
- **Golemio** (polohy, odjezdy, mimořádnosti) a **RSS mimořádností** jsou z práce vyřazeny.
- GTFS `stop_times`, `trips` a `calendar`: Silver je nepotřebuje a jejich převod je nejdražší. ZIP zůstává ve Files.
- Roční statistiky PID.

### 2.1 Azure SQL: dvě načtení

- **1. načtení:** plné. Velké tabulky APP_EVENT a TICKET_SALE jen v přiděleném termínu a nikdy během výuky. Smí se načíst po částech (např. po měsících), každá část jen jednou.
- **Watermark:** po 1. načtení se u velkých tabulek zapíše do `meta.run_log.watermark_to` nejvyšší načtený čas (TICKET_SALE `UPDATED_AT`, aplikační data čas události nebo relace). Počítá se nad řádky v Bronze s daným `_run_id`, ne dotazem na zdroj.
- **Čas uložený jako text:** v Azure SQL bývají časy uložené jako text (`nvarchar`). Části tabulky a přírůstek se proto vybírají přes převod na datum (`TRY_CONVERT(datetime2, …)`), ne porovnáním řetězců, a `watermark_to` se počítá jako datum. Řádky s prázdným časem nebo v jiném formátu se načtou jednou zvlášť, aby nevypadly.
- **2. načtení:** malé tabulky celé znovu. Velké tabulky jen přírůstek: řádky s časem ≥ `watermark_to` z 1. načtení **mínus 3 dny**. Překryv zachytí pozdě dorážející záznamy, jak požaduje Silver. Hodnotu tým přečte z `meta.run_log` a vloží do podmínky v dotazu Copy jobu, nebo do parametru `time_from` v `nb_ingest_azure_sql`. Po 2. načtení se `watermark_to` zapíše znovu.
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
| Copy job (jen pokud ho tým pro SQL použije) | `cj_<zdroj>` | `cj_sql4it433`, `cj_azuresql` |
| Notebook pro ingest zdroje | `nb_ingest_<zdroj>` | `nb_ingest_gtfs`, `nb_ingest_pid`, `nb_ingest_openmeteo`, `nb_ingest_nager`, `nb_ingest_csu`, `nb_ingest_praha`, `nb_ingest_azure_sql`, `nb_ingest_fabric_sql` |
| Sdílené funkce | `nb_common` | `nb_common` |
| Ostatní notebooky Bronze | `nb_bronze_<účel>` | `nb_bronze_load`, `nb_bronze_run_log`, `nb_bronze_migrace`, `nb_bronze_sources` |
| Pipeline | `pl_<účel>` | `pl_bronze_snimky`, `pl_bronze_jednorazove`, `pl_bronze_azure_sql`, `pl_ingest_gtfs` (jen GTFS, zastávky PID týž den) |
| Tabulka z databáze | `bronze.<název_tabulky_ze_zdroje_malými>` | `bronze.cestujici`, `bronze.ticket_sale` |
| Tabulka ze souboru nebo API | `bronze.<zdroj>_<objekt>` | `bronze.gtfs_routes`, `bronze.pid_stops`, `bronze.openmeteo_hourly`, `bronze.nager_holidays`, `bronze.csu_accommodation`, `bronze.praha_districts` |
| Karanténa | v Bronze se nepoužívá (kap. 5) | |
| Metadata | `meta.<tabulka>` | `meta.sources`, `meta.run_log` |
| Surové soubory | `Files/raw/<zdroj>/<YYYY-MM-DD>/<původní_název>` | `Files/raw/gtfs/2026-12-07/PID_GTFS.zip` |
| Kódy zdroje (`_source`) | malá písmena | `fabric_sql`, `azure_sql`, `gtfs`, `pid`, `openmeteo`, `nager`, `csu`, `praha` |

- Názvy **sloupců** zůstávají ze zdroje, jen malými písmeny, nic se nepřekládá ani nepřejmenovává (konvence gildy Git). Na snake_case se nepřevádí ani v Silveru, ten sloupce ze zdroje také nepřejmenovává.
- Pokud soubor má v názvu sloupce znak, který Delta nepovolí (mezera, čárka, závorka…), nahradí se podtržítkem a tým to uvede v README. Tuto výjimku navrhujeme doplnit do konvence gildy Git.
- Delta nerozlišuje velikost písmen, takže neuloží dva sloupce, jejichž názvy se liší jen jí. V takovém případě notebook zdroje jeden z nich výslovně přejmenuje (parametr `columns` v `ingest_files`) a tým to uvede v README. Jediný takový případ je ČSÚ: `Rezidence` (název země) zůstává `rezidence`, `REZIDENCE` (kód země) se ukládá jako `rezidence_id`. Jiná shoda názvů skončí chybou, nic se nepřejmenuje automaticky.
- Fabric SQL a Azure SQL nemají kolizní názvy tabulek, proto se prefix zdroje u databázových tabulek nepoužívá.

## 4. Technické sloupce

Šablona gildy Git. **Technické časy** (`_ingested_at`, časy v `meta.*`) jsou v UTC. Časy ze zdroje se nepřevádějí: v Delta mají typ `timestamp`, který se zobrazuje jako UTC, ale hodnota je čas zdroje. Zónu zdroje určuje `meta.sources.source_timezone` (kap. 5).

| Sloupec | Typ | Kde | Obsah |
| --- | --- | --- | --- |
| `_source` | string | všude | kód zdroje (viz kap. 3) |
| `_ingested_at` | string (ISO 8601, UTC) | všude | čas načtení. V notebooku začátek běhu, stejný pro všechny tabulky běhu. U Copy jobu se ukládá „Data extraction time“, pro to je použit název sloupce `_ingested_at`. Na timestamp se převádí až v Silver. |
| `_run_id` | string (UUID) | všude | ID běhu. U notebooku z pipeline (`@pipeline().RunId`), při ručním spuštění `uuid4()`. U Copy jobu se ukládá „Copy job run ID“. To se ukládá jako `_run_id` |
| `_snapshot_date` | date | GTFS, seznam zastávek PID | datum stažení snímku (slidy vyučující) |

`_observed_at` se nepoužívá, protože jediný zdroj, kterého se týkal, bylo Golemio.

Pokud už má existující Bronze tabulka `_ingested_at` typu `timestamp`, před dalším appendem se tento sloupec převede na text ISO 8601 v UTC.

U Copy jobu vyplní technické sloupce sám Copy job jako **audit columns** v jeho nastavení: `_ingested_at` = *Data extraction time*, `_run_id` = *Copy job run ID*, `_source` = *Custom* (statická hodnota, např. `azure_sql`).

Neúspěšný ingest, včetně plánovaného běhu, se opakuje jen ručně; automatický retry je vypnutý. Selhání se zapíše do `meta.run_log` se stavem `FAILED`. Před opakováním se ze všech dotčených Bronze tabulek smažou řádky původního běhu podle `_run_id`, i z tabulek, jejichž zápis skončil úspěšně. Potom se zopakuje celý běh s novým `_run_id`. Původní záznamy v `meta.run_log` zůstanou. U souborů a API se použije datum nového běhu. Viz [ruční postup](../templates/README.md#ruční-opakování-ingestu).

**Údržba:** po velkém načtení (APP_EVENT, TICKET_SALE) se sloučí malé soubory (`DeltaTable(...).optimize.compact()` v Python notebooku). Jinak údržba není potřeba.

**VACUUM se v Bronze nespouští.** Staré verze Delta tabulek jsou pojistka: chybně přepsanou tabulku jde vrátit přes `restore` na předchozí verzi. U Fabric SQL, které nejde načíst znovu, je to vedle zálohy ve Files jediná cesta zpět. Při 1–2 načteních za kurz zaberou staré verze zanedbatelné místo.

## 5. Obsah dat

| Téma | Pravidlo |
| --- | --- |
| Datové typy | Zůstávají ze zdroje, bez ztrátového převodu. Výjimka: SQL `time` Delta neumí, ukládá se jako text `HH:MM:SS` (`INSPECTION_TIME`, `INCIDENT_TIME`); hodnota se tím neztrácí. Jakoukoli jinou změnu typu tým uvede v README. |
| Časy | Beze změny, i když je Delta zobrazuje jako UTC (kap. 4). Časová zóna zdroje se zapíše do `meta.sources.source_timezone`. Fabric SQL: `Europe/Prague`. Azure SQL: `Europe/Prague` a `tz_verified = false`; zónu ověřuje gilda Silver podle svého standardu a výsledek zapíše do `meta.sources`. Převod na UTC dělá Silver. |
| Klíče | Zůstávají oba, `*_sk` i `*_id`. Vazby ve zdroji vedou přes `*_sk`. |
| Osobní údaje | Beze změny, pseudonymizuje až Silver (potřebuje původní hodnoty). Přístup ke schématu `bronze` omezuje gilda Git a governance. |
| Vnořený JSON | Ukládá se tak, jak přišel. Jednoduchá pole se smí rozbalit do sloupců, vnořené objekty zůstávají jako struktura. Výjimka: pole, které je ve všech záznamech prázdné, nemá typ a Delta ho neuloží, proto se celý takový sloupec uloží jako text JSON (městské části: `properties`). Hodnota se tím neztrácí. |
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
| `source_timezone` | `Europe/Prague`, `UTC` – vždy skutečná zóna (u neověřeného zdroje nejlepší odhad) |
| `tz_verified` | `true` / `false` – zóna je ověřená; Silver podle toho plní `_tz_verified` |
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
| `error_message` | text chyby nebo NULL (bez hodnot z osobních sloupců) |

**Kontrola počtů:** `rows_source` se nečte novým dotazem na zdroj, ale bere se:
- u SQL z počtu řádků, které notebook přečetl, u Copy jobu z výstupu běhu (Rows read),
- u souborů a API z počtu záznamů v uloženém souboru.

`rows_written` = počet řádků v Bronze s daným `_run_id`. Když se počty liší, `status = WARNING`.

U Copy jobu nemusí log vznikat automaticky: tým po běhu spustí notebook `nb_bronze_run_log`, který zapíše řádek do `meta.run_log`. `rows_source` převezme z výsledku běhu Copy jobu (Rows read), `rows_written` a `watermark_to` spočítá v Bronze. Při 1–2 načteních za kurz se automatizace nevyplatí.

## 7. Notebooky pro ingest

Šablonu notebooků `nb_common`, `nb_ingest_<zdroj>`, `nb_bronze_*` a pipeline vlastní gilda Git. Bronze od ní potřebuje tyto kroky:

1. **Parametry:** zdroj a cíl jsou v notebooku zdroje (u SQL vybrané tabulky v `source_tables`). Z pipeline přijde `run_id` = `@pipeline().RunId` (při ručním spuštění `uuid4()`) a `run_date`, u `nb_bronze_load` jeden pro všechny zdroje běhu.
2. **Stažení (soubory a API):** soubor nebo odpověď API se nejdřív uloží beze změny do `Files/raw/...`. Pokud soubor pro daný den už existuje, znovu se nestahuje.
3. **Zápis:** technické sloupce podle kap. 4 a append.
4. **Log:** řádek do `meta.run_log` za každou tabulku, i při chybě. `rows_written` se počítá v Bronze podle `_run_id`.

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
