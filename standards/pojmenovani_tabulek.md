# Konvence pojmenování
 
Všechny názvy jsou **malými písmeny, bez diakritiky, slova oddělená podtržítkem** (`snake_case`). Prefix vždy říká, o jakou věc jde. CI kontroluje prefixy položek, tabulek a technických sloupců.
 
## Položky ve Fabricu
 
| Druh | Formát | Příklad |
| --- | --- | --- |
| Lakehouse | `lh_team_<číslo>` | `lh_team_12` |
| Notebook | `nb_<vrstva>_<zdroj nebo tabulka>` | `nb_ingest_golemio`, `nb_bronze_sql4it433`, `nb_silver_cestujici` |
| Sdílený notebook s helpery | `nb_common` | `nb_common` |
| Pipeline | `pl_<účel>` | `pl_denni_sber`, `pl_bronze_full_load` |
| Copy job | `cj_<zdroj>` | `cj_sql4it433` |
| Prostředí (Environment) | `env_<účel>` | `env_python` |
 
Vrstva v názvu notebooku je jedna z: `ingest`, `bronze`, `silver`, `dq`, `gov`.
 
## Tabulky
 
| Druh | Formát | Příklad |
| --- | --- | --- |
| Bronze | `bronze_<entita>` nebo `bronze_<zdroj>_<entita>` | `bronze_cestujici`, `bronze_golemio_vehicle_positions` |
| Silver | `silver_<entita>` | `silver_cestujici`, `silver_vehicle_passages` |
| Karanténa | `quarantine_<tabulka bez prefixu>` | `quarantine_cestujici` |
| Technické tabulky | `meta_<účel>` | `meta_run_log`, `meta_sources`, `meta_dq_results` |
 
- Data z interní databáze se jmenují podle zdrojové tabulky (`CESTUJICI` → `bronze_cestujici`).
- Data z externích zdrojů mají v názvu i zdroj (`golemio`, `pid`, `openmeteo`, `nager`, `csu`).
- Povolené prefixy jsou jen `bronze_`, `silver_`, `quarantine_` a `meta_`. Testovací tabulky se do týmového lakehouse nezapisují.
- Tabulky leží ve schématu `dbo`. Pokud tým používá schémata podle vrstev (`bronze`, `silver`), prefix v názvu tabulky zůstává.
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
| `_ingested_at` | Bronze | Čas načtení v UTC |
| `_run_id` | Bronze, Silver | ID běhu, odkazuje na `meta_run_log` |
| `_valid_from`, `_valid_to`, `_is_current` | Silver | Historizace změn (SCD2) |
| `_dq_issues` | Silver | Seznam porušených DQ pravidel, `null` = bez problému |
 
