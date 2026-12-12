# Technická pravidla vrstvy Silver

Stav: návrh v0.1. Vychází z podkladů guildy Silver (`dpp-silver-standard/`).

Co má Silver obsahovat (model 3NF, DQ pravidla, historizace, pseudonymizace), určuje guilda Silver v `dpp-silver-standard/01-definice-standardu.md`. Tento dokument říká, jak to technicky provést ve Fabricu. Pojmenování se řídí [pojmenovani_tabulek.md](pojmenovani_tabulek.md), tady jsou jen doplňky pro Silver.

## Pojmenování (doplněk)

| Druh | Formát | Příklad |
|---|---|---|
| Historizovaná tabulka (SCD2) | `silver.<entita>_hist` | `silver.gtfs_route_hist` |
| Denní snímek | `silver.<entita>_snap` | `silver.rt_vehicle_position_snap` |
| Číselník | `silver.ref_<název>` | `silver.ref_sales_channel` |
| Mapování mezi zdroji | `silver.map_<zdroj>_to_<cíl>` | `silver.map_internal_stop_to_gtfs_stop` |

Přípony sloupců navíc k `pojmenovani_tabulek.md`:

| Význam | Formát | Příklad |
|---|---|---|
| Pseudonymizovaný klíč | `<identita>_key` | `passenger_key`, `email_key` |
| Místní datum a hodina odvozené z okamžiku | `<událost>_local_date`, `<událost>_local_hour` | `payment_local_date` |
| Čas jako sekundy od začátku provozního dne (GTFS) | `<událost>_time_sec` | `departure_time_sec` |
| Původní hodnota před mapováním na číselník | `<sloupec>_raw` | `channel_raw` |

* Sloupce převzaté ze zdroje se nepřejmenovávají. Výjimkou jsou okamžiky převedené do UTC, které dostanou příponu `_at`.
* Prefixy `silver_` a `meta_` v názvu se nepoužívají, vrstvu určuje schéma.

## Technické sloupce

| Sloupec | Typ | Tabulky | Obsah |
|---|---|---|---|
| `_source` | string | všechny | převzato z Bronze |
| `_run_id` | string (UUID) | všechny | běh, který řádek zapsal do Bronze, převzato |
| `_ingested_at` | timestamp (UTC) | všechny | čas načtení do Bronze; text ISO 8601 z Bronze se převede na timestamp v UTC |
| `_dq_issues` | string | všechny | kódy porušených DQ pravidel oddělené `;`, `null` = bez nálezu |
| `_valid_from`, `_valid_to`, `_is_current` | timestamp, timestamp, boolean | `_hist` | období platnosti verze |
| `_tz_verified` | boolean | zdroje s neověřenou zónou | `false`, dokud není zóna zdroje ověřená |

U starých dat bez `_ingested_at` (Bronze týmu 09 má jen `_loaded_at`) se stejný převod do UTC použije na `_loaded_at`. Existující timestamp v UTC se převezme přímo.

## Notebook a běh

* Python notebook bez Sparku. Data se zpracovávají v `polars` nebo `duckdb`, Delta tabulky se zapisují přes `deltalake`. Knihovny jsou v prostředí `env_python`, neinstalují se v notebooku.
* Silver čte jen z `bronze.*` a `Files/`. Ke zdroji se nikdy nepřipojuje.
* Přírůstkově se čte podle `_ingested_at` s watermarkem v `meta.watermarks`. Hodnota z Bronze (nebo náhradní `_loaded_at`) se převede na timestamp v UTC před porovnáním `>=`; duplicity odstraní MERGE.
* Zápis přes MERGE podle klíče tabulky. Klíč odpovídá zrnitosti: entita, u `_hist` entita a `_valid_from`, u `_snap` entita a datum snímku.
* Opakované spuštění se stejnými vstupy nesmí změnit výsledek.
* Silver musí jít kdykoli celý znovu sestavit z Bronze. Data v Silver se ručně neupravují.
* Tabulky z Fabric SQL se sestaví jednou z Bronze, bez MERGE a bez historizace.
* Každý běh zapíše do `meta.run_log` jeden řádek za cílovou tabulku, stejně jako Bronze.
* Při chybě notebook zapíše `FAILED` do `meta.run_log` a chybu znovu vyhodí, aby selhala i pipeline.
* Silver pipeline se spouští až po doběhnutí Bronze. Denní spotřeba týmu nesmí překročit 5 % kapacity.
* Převod času, HMAC, normalizace textu, vyhodnocení DQ pravidel a zápis logu jsou sdílené funkce v `nb_common`.

## Typy a časy

| Údaj | Typ | Pravidlo |
|---|---|---|
| Okamžik | `timestamp` v UTC | převod ze zóny zdroje, přípona `_at` |
| Kalendářní datum | `date` | místní pražské datum, nepřevádí se |
| Místní datum a hodina okamžiku | `date`, `int` | ukládá se u okamžiků, které se seskupují po dnech a hodinách |
| Čas GTFS (i přes 24:00) | `int` | sekundy od začátku provozního dne, přípona `_time_sec` |
| Částka | `decimal(18,2)` | bez měny ve zdroji platí CZK |
| Identifikátor | `string` | trim, velikost písmen beze změny |
| Text | `string` | trim, prázdný řetězec je `null` |
| Ano/ne | `boolean` | `A`, `Y`, `1`, `true` → `true`; `N`, `0`, `false` → `false`; jinak `null` a DQ varování |

* Zóna zdroje se čte z `meta.sources` (`source`, `source_timezone`, `tz_verified`). V kódu notebooku zóna napevno není.
* Bronze čas nepřevádí, čas se převádí jen jednou, a to v Silver.

## Kvalita dat a karanténa

| Tabulka | Obsah |
|---|---|
| `meta.dq_rule` | `rule_id`, tabulka, sloupec, popis, závažnost (`warning` / `quarantine`), výraz nebo práh, akce, aktivní |
| `meta.dq_results` | `run_id` běhu Silver, `rule_id`, počet zkontrolovaných řádků, počet selhání, čas vyhodnocení |
| `silver.quarantine_<tabulka>` | klíč řádku, `rule_id`, `run_id` běhu Silver, důvod, obsah řádku |

* `rule_id` je snake_case kód, např. `orphan_fk`, `birthdate_out_of_range`.
* Každá oprava dat musí mít pravidlo v `meta.dq_rule`.
* Karanténa může obsahovat osobní údaje. Přístup k ní je omezený stejně jako k Bronze.
* Při anomálii objemu (`volume_anomaly`) se do Silver nezapisuje a pipeline skončí chybou s upozorněním. Bronze se načítá dál.

## Pseudonymizace

* Pseudonymy se počítají HMAC-SHA256 až v Silver. Původní hodnoty zůstávají jen v Bronze.
* Tajný klíč je v Azure Key Vault a notebook ho čte přes `notebookutils.credentials.getSecret` pod identitou workspace nebo pipeline. Klíč nikdy není v kódu, v parametrech, ve výstupu buňky ani v logu.
* Klíč se nemění, stejný vstup dává vždy stejný pseudonym.
* `error_message` v `meta.run_log` ani `meta.dq_results` nesmí obsahovat hodnoty z osobních sloupců.
* Přístupy podle matice rolí ve standardu Silver nastavuje DataOps / Governance přes OneLake security.

## Rozdíly oproti podkladům guildy Silver

| Podklady Silver | Tento standard | Důvod |
|---|---|---|
| `silver_*`, `meta_*` | `silver.*`, `meta.*` | vrstvu určuje schéma (`pojmenovani_tabulek.md`) |
| `meta_dq_quarantine` | `silver.quarantine_<tabulka>` | `pojmenovani_tabulek.md` |
| `meta_dq_result` | `meta.dq_results` | `pojmenovani_tabulek.md` |
| `meta_source_config` | `meta.sources` | jedna tabulka zdrojů pro Bronze i Silver |
| `_loaded_at` | `_ingested_at` | potvrzeno lektory |
| `datetime2` | `timestamp` | typ v Delta tabulkách |
| `_silver_run_id` v `meta_dq_*` | `run_id` | v `meta.*` je běh vždy ten, který řádek zapsal |
