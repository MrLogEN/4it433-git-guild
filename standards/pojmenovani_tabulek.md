# Konvence pojmenování
 
Všechny názvy jsou **malými písmeny, bez diakritiky, slova oddělená podtržítkem** (`snake_case`). U položek říká prefix, o jakou věc jde, u tabulek to říká schéma. Pojmenování položek a tabulek v souborech změněných v PR hlídá kontrola CI Standardy Fabricu. Zatím jen varuje, dodržení konvence se proto ověřuje i při review PR.
 
## Položky ve Fabricu
 
| Druh | Formát | Příklad |
| --- | --- | --- |
| Lakehouse | `lh_team_<číslo>` | `lh_team_12` |
| Ingestový notebook pro Bronze | `nb_ingest_<zdroj>` | `nb_ingest_gtfs`, `nb_ingest_pid` |
| Ostatní notebooky Bronze | `nb_bronze_<účel>` | `nb_bronze_run_log`, `nb_bronze_migrace` |
| Notebook pro Silver, DQ nebo governance | `nb_<vrstva>_<zdroj nebo tabulka>` | `nb_silver_cestujici` |
| Sdílený notebook s helpery | `nb_common` | `nb_common` |
| Pipeline | `pl_<účel>` | `pl_denni_sber`, `pl_bronze_full_load` |
| Copy job | `cj_<zdroj>` | `cj_sql4it433` |
| Prostředí (Environment) | `env_<účel>` | `env_python` |
 
V obecném formátu je `<vrstva>` jedna z: `silver`, `dq`, `gov`. Ingestové notebooky `nb_ingest_*` slouží jen k načítání do Bronze. Vlastní formát průzkumných notebooků je níže.

### Průzkum dat

Průzkum dat (prohlížení, ad-hoc dotazy, zkoušení výběrů, např. výběr zastávek) patří jen do notebooků `nb_explore_<téma>`, např. `nb_explore_vyber_zastavek`.

- Notebooky `nb_explore_*` se nespouštějí automaticky: nevolá je pipeline, jiný notebook ani plán.
- Notebooky, které se spouštějí automaticky (z pipeline nebo podle plánu), průzkumný kód neobsahují.
 
## Tabulky
 
Vrstvu tabulky určuje **schéma**, ne prefix v názvu. Lakehouse proto musí mít zapnutá schémata (Lakehouse schemas).

| Druh | Formát | Příklad |
| --- | --- | --- |
| Bronze | `bronze.<entita>` nebo `bronze.<zdroj>_<entita>` | `bronze.cestujici`, `bronze.pid_stops` |
| Silver | `silver.<entita>` | `silver.cestujici`, `silver.prepravni_kontrola` |
| Karanténa | `<vrstva>.quarantine_<tabulka>` | `silver.quarantine_cestujici`, `bronze.quarantine_cestujici` |
| Technické tabulky | `meta.<účel>` | `meta.run_log`, `meta.sources`, `meta.dq_results` |
 
- Data z interní databáze se jmenují podle zdrojové tabulky (`CESTUJICI` → `bronze.cestujici`).
- Data z externích zdrojů mají v názvu i zdroj (`pid`, `openmeteo`, `nager`, `csu`).
- Povolená schémata jsou jen `bronze`, `silver` a `meta`. Do schématu `dbo` se nezapisuje. Testovací tabulky se do týmového lakehouse nezapisují.
- Název tabulky prefix vrstvy neopakuje: `bronze.cestujici`, ne `bronze.bronze_cestujici`.
- **Karanténa** obsahuje řádky, které neprošly kontrolou při zápisu do vrstvy. Leží ve schématu této vrstvy vedle tabulky, kterou hlídá, s prefixem `quarantine_` (`silver.cestujici` → `silver.quarantine_cestujici`).
- **Mapování a číselníky** mají výjimku pouze ve schématu `silver`: používají prefixy `map_` a `ref_` podle [standardu Silver](silver.md#21-schémata-a-tabulky). Jiné prefixy tohoto druhu se nepoužívají.
- **Technické tabulky** (logy běhů, seznam zdrojů, výsledky DQ) nepatří žádné vrstvě, a proto mají vlastní schéma `meta`.
## Sloupce
 
**Bronze** přebírá názvy sloupců ze zdroje, jen malými písmeny. Nic se nepřekládá ani nepřejmenovává.
 
**Silver** používá tyto přípony:
 
| Význam | Formát | Příklad |
| --- | --- | --- |
| Technický (surrogate) klíč | `<entita>_sk` | `person_sk`, `inspection_case_sk` |
| Business identifikátor | `<entita>_id` | `case_id`, `payment_id` |
| Datum | `<událost>_date` | `issue_date`, `due_date` |
| Datum a čas | `<událost>_at` | `inspection_at`, `resolved_at` |
| Částka | `<význam>_amount` | `refund_amount`, `outstanding_amount` |
| Počet | `<co>_count` | `passenger_count` |
| Ano/ne | `is_<stav>` nebo `has_<věc>` | `is_current`, `has_police_assistance` |
 
- Cizí klíč se jmenuje **stejně jako klíč v cílové tabulce** (`person_sk` v kontrolách i v cestujících).
- Nové odvozené sloupce pojmenováváme anglicky, ve stejném stylu jako zdrojová data.
## Technické sloupce
 
Začínají podtržítkem, aby se nepletly s daty.
 
| Sloupec | Vrstva | Význam |
| --- | --- | --- |
| `_source` | Bronze | Odkud data přišla (název zdroje nebo souboru) |
| `_ingested_at` | Bronze, Silver | Čas načtení v UTC: v Bronze text ISO 8601, v Silver timestamp |
| `_run_id` | Bronze, Silver | ID běhu, odkazuje na `meta.run_log` |
| `_valid_from`, `_valid_to`, `_is_current` | Silver | Historizace změn (SCD2) |
| `_dq_issues` | Silver | Seznam porušených DQ pravidel, `null` = bez problému |
 
