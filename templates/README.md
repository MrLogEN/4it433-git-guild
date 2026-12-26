# Šablony pravidel pro GitHub

## Vysvětlení

Rulesety odpovídají [modelu větví](../standards/model_vetvi.md): commity z Fabricu i menší úpravy jdou **rovnou do `dev`**, do `main` se změny dostávají jen přes schválený pull request (PR) z `dev`.

| Šablona | Co vynucuje |
| --- | --- |
| [`main-protection.json`](main-protection.json) | Blokuje force push do `main` a smazání větve, vyžaduje schválený PR pro změny, povoluje jen slučování přes merge commit a vyžaduje úspěšné kontroly guildy (kontrola `guild / Výsledek`). |
| [`dev-protection.json`](dev-protection.json) | Blokuje smazání větve `dev`. Force push povoluje, aby šlo [opravit zprávu commitu](../standards/model_vetvi.md#oprava-zprávy-commitu-v-dev). PR nevyžaduje, aby šlo commitovat z Fabricu přes Source control. |

Další soubory pro týmové repozitáře (postup zapojení je v [hlavním README](../README.md#zapojení-kontrol-do-týmového-repozitáře)):

| Soubor | Kam ho dát | K čemu |
| --- | --- | --- |
| [`pr_check.yaml`](pr_check.yaml) | `.github/workflows/pr_check.yaml` | Spouští kontroly guildy u každého PR a kontrolu tajných klíčů při pushi do `dev` |
| [`pull_request_template.md`](pull_request_template.md) | `.github/pull_request_template.md` | Šablona popisu PR s checklistem |
| [`AGENTS.md`](AGENTS.md), [`CLAUDE.md`](CLAUDE.md) | kořen repozitáře | Pokyny pro AI asistenty podle pravidel guildy |
| [`CODEOWNERS`](CODEOWNERS) | `.github/CODEOWNERS` | Code owneři, jejichž schválení vyžaduje ruleset pro `main` |
| [`classification_cestujici.yml`](classification_cestujici.yml) | `docs/klasifikace/cestujici.yml` | Vzor klasifikace sloupců, jeden soubor na tabulku Bronze |
| [`fabric/`](fabric/) | složka s Fabric položkami v repozitáři | Vzorové notebooky a pipeline pro Bronze a Silver, viz [níže](#vzorové-notebooky-a-pipeline) |

Šablona pro `main` vyžaduje schválení od code ownera a schválení posledního pushnutí, které změnilo obsah PR, někým jiným než jeho autorem. Jedno schválení může splnit obě podmínky, pokud ho po posledním pushnutí udělí code owner, který tento push neprovedl.

### Vzorové notebooky a pipeline

Šablony podle [Bronze standardu](../standards/bronze.md), [standardu Silver](../standards/silver.md) a [governance](../standards/governance.md). Všechny notebooky jsou čistý Python bez Sparku a společné funkce berou z `nb_common`.

| Položka | Co dělá |
| --- | --- |
| [`nb_common`](fabric/nb_common.Notebook/notebook-content.py) | Sdílené funkce. Společné: `log_run` (řádek do `meta.run_log`), `safe_error` a `print_error`. Bronze: `fetch_raw` (surový soubor do `Files/raw/`), `write_bronze` (technické sloupce a append). Silver podle standardu Silver V2: čtení dokončených dávek Bronze, převod času i z textu se zachováním původní hodnoty a pravidly pro změnu času, pseudonymizace HMAC ve formátu `["v1", domain, hodnota]`, technický klíč a hash obsahu SHA-256, deduplikace, SCD2 (`build_hist`), DQ pravidla s reakcemi, `meta.dq_issue` a karanténou, MERGE a watermark. |
| [`nb_bronze_load`](fabric/nb_bronze_load.Notebook/notebook-content.py) | Spustí zdroje z parametru `sources` (soubory a API) postupně v jedné relaci. |
| [`nb_ingest_openmeteo`](fabric/nb_ingest_openmeteo.Notebook/notebook-content.py) | Ingest z API: archiv počasí do `bronze.openmeteo_hourly`, se souřadnicemi `latitude` a `longitude`. |
| [`nb_ingest_gtfs`](fabric/nb_ingest_gtfs.Notebook/notebook-content.py) | Ingest souboru: ZIP s GTFS do `bronze.gtfs_agency`, `gtfs_routes`, `gtfs_route_sub_agencies` a `gtfs_stops`, se sloupcem `_snapshot_date`. |
| [`nb_ingest_pid`](fabric/nb_ingest_pid.Notebook/notebook-content.py), [`nb_ingest_nager`](fabric/nb_ingest_nager.Notebook/notebook-content.py), [`nb_ingest_csu`](fabric/nb_ingest_csu.Notebook/notebook-content.py), [`nb_ingest_praha`](fabric/nb_ingest_praha.Notebook/notebook-content.py) | Ingest seznamu zastávek PID, státních svátků, ubytování ČSÚ a hranic městských částí. |
| [`nb_ingest_azure_sql`](fabric/nb_ingest_azure_sql.Notebook/notebook-content.py), [`nb_ingest_fabric_sql`](fabric/nb_ingest_fabric_sql.Notebook/notebook-content.py) | Ingest SQL zdrojů po tabulkách a dávkách, alternativa ke Copy jobu. |
| [`nb_bronze_run_log`](fabric/nb_bronze_run_log.Notebook/notebook-content.py) | Zápis běhu Copy jobu (Fabric SQL, Azure SQL) do `meta.run_log`: `rows_source` z výsledku Copy jobu, `rows_written` a `watermark_to` spočítá v Bronze. |
| [`nb_bronze_migrace`](fabric/nb_bronze_migrace.Notebook/notebook-content.py) | Převod už načteného Fabric SQL (`dbo.bronze_*`, `_loaded_at`) do `bronze.<tabulka>` podle kap. 2.3: záloha, převod, kontrola počtů, úklid. |
| [`nb_bronze_sources`](fabric/nb_bronze_sources.Notebook/notebook-content.py) | Vzor tabulky `meta.sources` se všemi zdroji ze standardu. |
| [`nb_silver_cestujici`](fabric/nb_silver_cestujici.Notebook/notebook-content.py) | Vzor Silver notebooku: pravidla DQ v `meta.dq_rule`, klasifikace podle [`classification_cestujici.yml`](classification_cestujici.yml), DQ před pseudonymizací, deduplikace, zápis do `silver.cestujici`. |
| [`pl_bronze_snimky`](fabric/pl_bronze_snimky.DataPipeline/pipeline-content.json) | GTFS a seznam zastávek PID v jednom běhu přes `nb_bronze_load`, 2× za kurz. |
| [`pl_bronze_jednorazove`](fabric/pl_bronze_jednorazove.DataPipeline/pipeline-content.json) | Open-Meteo, svátky, ČSÚ a hranice městských částí v jednom běhu přes `nb_bronze_load`, 1×. |
| [`pl_bronze_azure_sql`](fabric/pl_bronze_azure_sql.DataPipeline/pipeline-content.json) | Azure SQL po tabulkách přes `nb_ingest_azure_sql`. |
| [`pl_ingest_gtfs`](fabric/pl_ingest_gtfs.DataPipeline/pipeline-content.json) | Pipeline pro `nb_ingest_gtfs`: předá `run_id` (`@pipeline().RunId`) a `run_date`. Bez plánu, opakování vypnuté. |
| [`pl_silver`](fabric/pl_silver.DataPipeline/pipeline-content.json) | Pipeline pro Silver: spustí `nb_silver_cestujici`, další Silver notebooky se přidají jako další aktivity. |

**Jeden notebook na zdroj** (`nb_ingest_<zdroj>`, Bronze kap. 2). Hodnoty označené `doplňte` nebo `TODO` (např. URL) vyplňte před spuštěním. Fabric SQL a Azure SQL načte tým buď notebookem `nb_ingest_fabric_sql` / `nb_ingest_azure_sql`, nebo Copy jobem. Po každém běhu Copy jobu spusťte `nb_bronze_run_log`.

**Jak notebook převezme funkce z `nb_common`:** Hned za buňkou parametrů je samostatná buňka s `%run nb_common`. Smí obsahovat jen tento jeden řádek: žádný další kód, komentář ani jiný magic příkaz, jinak Fabric skončí chybou `MagicUsageError: %run cannot run with other code or magic commands`. V další buňce je první řádek kódu `common = globals()["common"]` a funkce se volají jako `common.write_bronze(...)`. Přes `globals()` je to kvůli ruffu: funkce vložené přes `%run` by jinak hlásil jako nedefinované (F821). V Gitu je buňka uložená jako holý řádek `%run nb_common`, tak ji zapisuje sám Fabric. Zápis `# MAGIC %run nb_common` patří Spark notebookům a Fabric z něj při importu Python notebooku udělá `%run nb_common%run nb_common`, na kterém běh skončí chybou `MagicUsageError`. Holý řádek není platný Python, lint a kontrola standardů Fabricu ho proto přeskakují.

**Co šablony dodržují:**

- Bronze data neopravuje. Názvy sloupců jsou jen malými písmeny a znaky, které Delta nepovolí, se nahradí podtržítkem. Vnořené objekty JSON zůstávají jako struktura, rozbalují se jen jednoduchá pole (`hourly`).
- `_source` je kód zdroje a `_ingested_at` začátek běhu jako text ISO 8601 v UTC, stejně jako u Copy jobu. `_run_id` přichází z pipeline, při ručním spuštění je to nové `uuid4`. `_snapshot_date` mají jen GTFS a seznam zastávek PID, `_observed_at` se nepoužívá.
- Surový soubor se uloží beze změny do `Files/raw/<zdroj>/<YYYY-MM-DD>/<původní_název>`. Když pro daný den už existuje, znovu se nestahuje.
- `meta.run_log` má sloupce podle Bronze kap. 6 a navíc `input_run_ids`: Silver do něj zapíše ID použitých dávek Bronze (`_run_id`) oddělená `;`, Bronze ho nechává prázdný. Sloupec s chybou se jmenuje `error_message`, stejně jako v `standards/silver.md`. `log_run` se volá ve `finally`, takže se zapíše i neúspěšný běh. Když nesedí `rows_source` a `rows_written`, stav je `WARNING`.
- Do sloupce `error_message` se zapisuje jen typ chyby, u HTTP stavový kód, u databáze SQLSTATE a funkce, kde chyba vznikla. Text výjimky může obsahovat token z URL nebo osobní údaj, proto se nezapisuje ani nevypisuje. `print_error` vypíše do výstupu buňky stejný bezpečný text a řádky tracebacku bez textu výjimky. Notebook chybu vyhazuje jako `raise RuntimeError(common.safe_error(e)) from None`, aby původní text nevypsal ani Fabric.
- Tajné hlavičky pro API: `common.fetch_raw(url, ..., secrets={"X-Api-Key": "nazev-tajemstvi"}, key_vault_url="https://<nazev>.vault.azure.net/")`. Hodnotu notebook načte z Key Vault pod identitou běhu a pošle ji jen přes HTTPS bez přesměrování. Veřejné hlavičky patří do `headers`.

### Příprava

1. Ve workspace smažte notebooky se stejnými názvy jako v ZIPu, včetně starších kopií s `(1)`. Data v lakehouse to nesmaže.
2. Importujte všech souborů `.ipynb` (**Import → Notebook → From this computer**).
3. Zkontrolujte názvy: přesně `nb_common`, `nb_bronze_load`, `nb_ingest_gtfs`… bez `(1)`. `%run` hledá notebook podle názvu.
4. Ověřte, že lakehouse `lh_team_<N>` existuje a má zapnutá schémata. Notebooky si ho najdou samy podle parametru `lakehouse`, k notebooku ho připojovat nemusíte.
5. Na `TICKET_SALE` a `APP_EVENT` si zjistěte přidělený termín. Mimo něj je nenačítejte.

Před prvním během zjistěte, co už tým načetl, ať nic nenačítáte dvakrát. V SQL endpointu `lh_team_<N>`:

```sql
SELECT TABLE_SCHEMA, TABLE_NAME
FROM INFORMATION_SCHEMA.TABLES
WHERE TABLE_SCHEMA IN ('bronze', 'meta', 'dbo')
ORDER BY TABLE_SCHEMA, TABLE_NAME
```

Pokud existuje `meta.run_log`, ukažte si i dřívější běhy:

```sql
SELECT run_id, target_table, status, rows_source, rows_written, started_at
FROM meta.run_log
ORDER BY started_at
```

![alt](img_ingest_architecture.jpg)


### Načítání pro snímek GTFS a zastávek PID

Standard chce dva snímky: před 13. 12. a po 13. 12. (změna jízdních řádů). Ke dni 17. 12. jde načíst už jen snímek po změně. Pokud ho už máte, tento krok vynechte.

1. Otevřete `nb_bronze_load` a v buňce parametrů nastavte `sources = "gtfs,pid"`. `run_id` a `run_date` nechte prázdné.
2. **Run all.** Nahoře ve výstupu je `run_id: …`, pod ním řádek za každou tabulku.
3. Zastavte relaci.

### Načítání pro jednorázové zdroje

Open-Meteo, svátky Nager, ČSÚ a hranice městských částí se načítají jednou, jedním během.

1. V `nb_bronze_load` nastavte `sources = "openmeteo,nager,csu,praha"`, ostatní parametry prázdné.
2. **Run all.** ČSÚ má kolem 458 tisíc řádků, celý běh trvá jednotky minut.
3. Zastavte relaci.

Zdroje, které už máte se stavem `SUCCESS`, ze seznamu `sources` vynechte. Když ve městských částech selže chyba `KeyError`, ArcGIS soubor ještě nevygeneroval: otevřete URL z `nb_ingest_praha` jednou v prohlížeči, smažte řádky běhu ze všech jeho tabulek (část o selhání) a spusťte běh znovu se stejným `sources`.


### Načítání Azure SQL pomocí notebooku

Vše přes notebook `nb_ingest_azure_sql` (server je doplněný, přihlášení jde vaším účtem Entra). Každé spuštění = jeden běh s vlastním `_run_id`. Parametry, které nejsou uvedené, nechte prázdné a `time_check = "false"`.

**5a. Malé tabulky (kdykoli)**

| Parametr | Hodnota |
| --- | --- |
| `source_tables` | `APP_USER,APP_SESSION,APP_CAMPAIGN,APP_STORE_REVIEW` |

**5b. Velké tabulky (jen v přiděleném termínu)**

Nejdřív kontrola času, která jen spočítá řádky ve zdroji a nic nezapíše:

| Parametr | Hodnota |
| --- | --- |
| `source_tables` | `TICKET_SALE` |
| `time_column` | `UPDATED_AT` |
| `time_check` | `true` |

Výpis ukáže rozsah časů a kolik řádků má prázdný čas nebo jiný formát. Pak načtěte tabulku po měsících, každý měsíc jen jednou. **Nebo je možné uvést název tabulky a načítat najednou**:

| Parametr | Hodnota |
| --- | --- |
| `source_tables` | `TICKET_SALE` |
| `time_column` | `UPDATED_AT` |
| `time_from` | `2026-01-01` (včetně) |
| `time_to` | `2026-02-01` (bez), další běh `2026-02-01` až `2026-03-01` atd. podle rozsahu z kontroly |

Poslední část s prázdným `time_to`. Řádky bez času nebo v jiném formátu (pokud je kontrola našla) načtěte jednou zvlášť: prázdný `time_column`, `sql_where = "TRY_CONVERT(datetime2, [UPDATED_AT]) IS NULL"`.

Stejně `APP_EVENT` se sloupcem času události (název ověřte ve zdroji). Po načtení velké tabulky sloučte malé soubory: v Python notebooku po `%run nb_common` zavolejte `common.use_lakehouse("lh_team_<N>")` a `common.open_table("bronze.ticket_sale").optimize.compact()`.

**5c. 2. načtení (druhá polovina prosince)**

1. Malé tabulky stejně jako 5a.
2. Velké tabulky jen přírůstek: `time_from` = nejvyšší `watermark_to` z 1. načtení (dotaz v části o kontrole) **mínus 3 dny**, `time_to` prázdné. Například `watermark_to = 2026-08-01 23:59:59` → `time_from = "2026-07-29"`.

Běh je v pořádku, když má každá jeho tabulka v `meta.run_log` stav `SUCCESS`, `rows_source` = `rows_written` a prázdný `error_message`:


## Použití

1. Zkopírujte potřebné složky (vždy i `nb_common`) do složky s Fabric položkami ve svém repozitáři, commitněte je do `dev` a ve Fabricu klikněte v Source control na **Update**. Ve Fabricu ověřte, že buňka `%run nb_common` zůstala magic příkazem a že v ní není nic jiného.
2. Spusťte `nb_bronze_sources`. Hodnoty označené `doplňte` vyplňte před tím.
3. Ingest spouštějte jen tak často, jak určuje Bronze kap. 2. Notebooky řádky jen přidávají (append-only), každé spuštění zapíše do Bronze další kopii. Ze stejného důvodu mají pipeline vypnuté opakování (`retry`).
4. Silver spouštějte až po doběhnutí Bronze. `read_bronze` to ověří: dávka Bronze bez dokončeného běhu (`SUCCESS` nebo `WARNING`) v `meta.run_log` ukončí Silver chybou. U Copy jobu proto nejdřív zapište log přes `nb_bronze_run_log`. Když zápis logu skončí `FAILED`, opravte příčinu a spusťte ho znovu se stejným `run_id` i `started_at`, původní řádek nemažte. HMAC klíč je v Key Vault, pipeline dostane jen adresu trezoru a název tajemství.
5. Pravidla DQ drží každý Silver notebook v seznamu `RULES` a zapíše je do `meta.dq_rule` přes `register_dq_rules`. Každé pravidlo má kód, podmínku, závažnost, reakci (`warning`, `set_null`, `quarantine`, `stop`) a odpovědnou doménu. Kódy pravidel musí odpovídat [registru](../standards/silver.md#11-registr-pravidel-dq). Tabulky `_hist` potřebují všechna čtyři pravidla `hist_*`, která označuje `flag_hist`. Hodnotu `owner_domain` doplňte podle registru pravidel DQ. `register_dq_rules` zapisuje přes MERGE podle `rule_id` a `target_table`, takže paralelní Silver notebooky si pravidla nepřepíšou. MERGE nepřidává sloupce: starší tabulka `meta.dq_rule` bez `action` nebo `owner_domain` se při prvním zápisu jednorázově přepíše s novým schématem. Tento první běh nespouštějte souběžně s dalšími Silver notebooky.

Existující Bronze tabulka s `_ingested_at` typu `timestamp` se před dalším appendem musí převést na text. `write_bronze` jinak skončí chybou.

#### Ruční opakování ingestu

Automatický retry zůstává vypnutý (`retry: 0`) i u plánovaných běhů.

1. Po skončení neúspěšného běhu najděte jeho `_run_id` a všechny cílové tabulky podle parametrů běhu a `meta.run_log`. U Copy jobu použijte ID z historie běhů a pokud záznam chybí, zapište ho přes `nb_bronze_run_log` s `copy_status = FAILED`.
2. Z každé dotčené Bronze tabulky smažte pouze řádky s `_run_id` původního běhu, včetně tabulek se stavem `SUCCESS`. V Python notebooku použijte `DeltaTable.delete` s podmínkou `_run_id = '<ID původního běhu>'`. Ověřte, že tento běh v cílových tabulkách nezanechal řádky. Záznamy v `meta.run_log` nemažte.
3. Ručně spusťte celý ingest se stejnými parametry zdroje (u Copy jobu včetně případné podmínky pro část tabulky) a novým `_run_id`. Pro soubory a API se použije datum nového běhu v UTC, nikoli soubor z předchozího dne.

### Import do cílového repozitáře

**Nejdřív ověřte, že váš repozitář rulesety umí.** Na bezplatném plánu GitHubu fungují rulesety jen ve veřejných repozitářích, soukromý repozitář potřebuje plán Pro (je ve studentském balíčku GitHub Education) nebo Team. Když import nejde, dejte vědět guildě: ochranu větví pak nahrazuje jen domluva v týmu a kontroly v CI, které merge samy nezablokují.

1. Před aktivací pravidel připravte větve `main` a `dev` a v obou nastavte `.github/CODEOWNERS` podle šablony [`CODEOWNERS`](CODEOWNERS). Pokud má být schválení od code ownera povinné pro každý PR, pokryjte všechny soubory, například výchozím pravidlem `* @uzivatel`, kde má uvedený uživatel právo zápisu do repozitáře. Určete alespoň dva code ownery, jinak autor posledního pushe nemá, kdo by mu PR schválil.
2. V cílovém repozitáři otevřete **Settings → Rules → Rulesets → New ruleset → Import a ruleset**. Nahrajte každý JSON samostatně, zkontrolujte cílové větve a pravidla uložte. Šablony mají nastavený stav **Active**, takže po uložení začnou platit.

### Povinné kontroly v rulesetu pro `main`

Ruleset pro `main` vyžaduje jedinou kontrolu `guild / Výsledek` z [`pr_check.yaml`](pr_check.yaml). Ta selže, když selhala kterákoli kontrola guildy: tajné klíče, lint, název PR (při `enforce-pr-title: true`, výchozí stav), zprávy commitů (při `enforce-commit-messages: true`, výchozí stav), standardy Fabricu (při `enforce-fabric-standards: true`, výchozí stav), povinné sekce README (při `enforce-readme-sections: true`, výchozí stav), klasifikace sloupců (při `enforce-classification: true`, výchozí stav) nebo zdrojová větev PR. PR do `main` pak nejde sloučit. Kontroly hlídají jen nový kód: gitleaks commity z PR, ruff soubory změněné v PR. Starý kód v nezměněných souborech merge nezablokuje. Výjimkou je `README.md`, jeho povinné sekce se kontrolují při každém PR.

**Ruleset pro `main` importujte až ve chvíli, kdy je `pr_check.yaml` v `dev` a kontroly v PR běží.** Jinak se kontrola `guild / Výsledek` nikdy neohlásí a žádný PR do `main` nepůjde sloučit. Job `guild` v `pr_check.yaml` nepřejmenovávejte, název kontroly by přestal sedět. Kontroly z pushe do `dev` se jmenují `guild-push / …` a ruleset je nevyžaduje.
