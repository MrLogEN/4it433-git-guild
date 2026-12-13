# Šablony pravidel pro GitHub

## Vysvětlení

Rulesety odpovídají [modelu větví](../standards/model_vetvi.md): commity z Fabricu i menší úpravy jdou **rovnou do `dev`**, do `main` se změny dostávají jen přes schválený pull request (PR) z `dev`.

| Šablona | Co vynucuje |
| --- | --- |
| [`main-protection.json`](main-protection.json) | Blokuje force push do `main` a smazání větve, vyžaduje schválený PR pro změny, povoluje jen slučování přes merge commit a vyžaduje úspěšné kontroly guildy (kontrola `guild / Výsledek`). |
| [`dev-protection.json`](dev-protection.json) | Blokuje force push do `dev` a smazání větve. PR nevyžaduje, aby šlo commitovat z Fabricu přes Source control. |
| [`commit-message-format.json`](commit-message-format.json) | Kontroluje první řádek zpráv commitů na všech větvích. Vyžaduje, aby cílový repozitář podporoval **Restrict commit metadata**. |

Další soubory pro týmové repozitáře (postup zapojení je v [hlavním README](../README.md#zapojení-kontrol-do-týmového-repozitáře)):

| Soubor | Kam ho dát | K čemu |
| --- | --- | --- |
| [`pr_check.yaml`](pr_check.yaml) | `.github/workflows/pr_check.yaml` | Spouští kontroly guildy u každého PR a kontrolu tajných klíčů při pushi do `dev` |
| [`pull_request_template.md`](pull_request_template.md) | `.github/pull_request_template.md` | Šablona popisu PR s checklistem |
| [`AGENTS.md`](AGENTS.md), [`CLAUDE.md`](CLAUDE.md) | kořen repozitáře | Pokyny pro AI asistenty podle pravidel guildy |
| [`CODEOWNERS`](CODEOWNERS) | `.github/CODEOWNERS` | Code owneři, jejichž schválení vyžaduje ruleset pro `main` |
| [`fabric/`](fabric/) | složka s Fabric položkami v repozitáři | Vzorový Bronze notebook a pipeline, viz [níže](#vzorový-bronze-notebook-a-pipeline) |

Šablona pro `main` vyžaduje schválení od code ownera a schválení posledního pushnutí, které změnilo obsah PR, někým jiným než jeho autorem. Jedno schválení může splnit obě podmínky, pokud ho po posledním pushnutí udělí code owner, který tento push neprovedl.

### Vzorový Bronze notebook a pipeline

Jeden notebook pro všechny Bronze ingesty. Co a odkud načte, určují jen parametry z pipeline, kód se nemění. Ukazuje technické sloupce, zápis jen přidáním a zápis do `meta.run_log` při úspěchu i chybě.

Notebook stejně jako Copy job zapisuje `_ingested_at` jako text ISO 8601 v UTC. Před dalším appendem do existující Bronze tabulky s typem `timestamp` je potřeba tento sloupec převést na text.

| Položka | Co dělá |
| --- | --- |
| [`nb_bronze_ingest`](fabric/nb_bronze_ingest.Notebook/notebook-content.py) | Python notebook bez Sparku. Načte zdroj podle `source_type`, převede názvy sloupců na `snake_case`, přidá `_source`, `_ingested_at`, `_run_id`, zapíše data do `bronze` a za každou cílovou tabulku řádek do `meta.run_log`. Když některá tabulka selže, skončí chybou. |
| [`pl_bronze_ingest`](fabric/pl_bronze_ingest.DataPipeline/pipeline-content.json) | Pipeline s parametry pro všechny typy zdrojů. Spustí notebook a předá mu je spolu s `run_id` a `pipeline_run_id` (`@pipeline().RunId`). |

**HTTP hlavičky pro API a soubory:** Volitelný parametr `http_headers` je JSON text pro `api_url` i `file_url`. Bez hlaviček stačí výchozí `{}`.

```json
{
  "headers": {"Accept": "application/json"},
  "key_vault_url": "https://<nazev>.vault.azure.net/",
  "secrets": {"X-Api-Key": "nazev-tajemstvi"}
}
```

Do `headers` patří jen veřejné hodnoty. `secrets` mapuje název hlavičky na název tajemství v Azure Key Vault. Notebook hodnotu načte přes `notebookutils.credentials.getSecret` pod identitou běhu, která musí mít přístup k tajemství. Pro tajné hlavičky zadejte přímo cílové HTTPS URL bez přesměrování.

Parametry podle typu zdroje:

| `source_type` | Parametry | Cílová tabulka | Navíc |
| --- | --- | --- | --- |
| `sql` | `sql_server`, `sql_database`, `sql_schema`, `source_tables` (čárkami oddělené), volitelně `sql_where` | `bronze.<tabulka>` | `sql_where` slouží k načtení velké tabulky po částech |
| `api` | `api_url`, `target_table`, volitelně `json_path` (cesta k seznamu záznamů v odpovědi, např. `hourly`) | `bronze.<source_code>_<target_table>` | surová odpověď ve `Files/raw/`, sloupec `_observed_at` |
| `file` | `file_url`, `file_members` (soubory ze ZIPu) nebo `target_table`, `csv_separator`, `csv_encoding` | `bronze.<source_code>_<soubor>` | surový soubor ve `Files/raw/`, sloupec `_snapshot_date` |

Společné parametry jsou `lakehouse` (název lakehouse) a `source_code` (kód zdroje, jde do názvu tabulky a do `_source`). Surové soubory se ukládají do `Files/raw/<source_code>/<YYYY-MM-DD>/<původní_název>` podle data běhu v UTC. Pokud už soubor na této cestě existuje, notebook ho použije bez nového stahování. Pro API bez přípony se doplní `.json`.

U znovu použité odpovědi API je `_observed_at` čas poslední změny raw souboru v OneLake, případně `null`, pokud není dostupný.

Použití:

1. Zkopírujte obě složky do složky s Fabric položkami ve svém repozitáři, commitněte je do `dev` a ve Fabricu klikněte v Source control na **Update**.
2. Pro každý zdroj vytvořte vlastní pipeline (nebo aktivitu) s jeho hodnotami parametrů. Notebook se nemění.
3. SQL používá token z `notebookutils`. Tajné hodnoty pro API a soubory nastavte přes Key Vault.
4. Notebook řádky jen přidává (append-only), takže každé spuštění zapíše do Bronze další kopii. Pipeline proto spouštějte jen tak často, jak určují pravidla lektorů: Fabric SQL jednou, Azure SQL dvakrát, velké tabulky po částech přes `sql_where` a každou část jednou. Ze stejného důvodu má pipeline vypnuté opakování (`retry`).

#### Ruční opakování ingestu

Automatický retry zůstává vypnutý (`retry: 0`) i u plánovaných běhů.

1. Po skončení neúspěšného běhu najděte jeho `_run_id` a všechny cílové tabulky podle parametrů běhu a `meta.run_log`. U Copy jobu použijte ID z historie běhů a doplňte `FAILED` do logu, pokud záznam chybí.
2. Z každé dotčené Bronze tabulky smažte pouze řádky s `_run_id` původního běhu, včetně tabulek se stavem `SUCCESS`. V Python notebooku použijte `DeltaTable.delete` s podmínkou `_run_id = '<ID původního běhu>'`. Ověřte, že tento běh v cílových tabulkách nezanechal řádky. Záznamy v `meta.run_log` nemažte.
3. Ručně spusťte celý ingest se stejnými parametry zdroje (včetně případného `sql_where`) a novým `_run_id`. Pro soubory a API se použije datum nového běhu v UTC, nikoli soubor z předchozího dne.

### Formát zpráv commitů

Ruleset `commit-message-format.json` je **volitelný**. Pravidla pro text commit zpráv (*metadata restrictions*) nabízí GitHub jen organizacím s plánem Enterprise. Když import selže nebo pravidlo v nabídce chybí, ruleset vynechte, zprávy pak hlídá jen CI.

Ruleset kontroluje jen **první řádek** zprávy, tělo pod ním je volné. Merge commity (`Merge …`) a revert commity (`Revert "…"`) pouští bez kontroly, stejně jako CI.

```regex
^(?:Merge |Revert "|(ingest|bronze|silver|dq|gov|explore|sablony|ci|infra|docs|milnik)(\([a-z0-9_-]+\))?!?: (?:[^\s\p{Lu}.]|[^\s\p{Lu}].{0,66}[^.\n])(?:\n|$))
```

Platné příklady: `docs: upřesnění pravidel`, `silver(model_1)!: změna schématu` a jakákoli z nich s tělem odděleným prázdným řádkem. Po `: ` popis nesmí začínat velkým písmenem ani bílým znakem, nesmí končit tečkou a může mít nejvýše 68 znaků. Rulesety používají syntaxi RE2 bez lookaheadu, proto ruleset nehlídá přesně limit 72 znaků na celý první řádek (pustí popis do 68 znaků bez ohledu na délku oblasti a předmětu, takže první řádek může být i delší než 72). Přesnou délku a ostatní pravidla hlídá CI, viz [konvence commit zpráv](../standards/commit.md#kontrola-v-ci).

### Import do cílového repozitáře

**Nejdřív ověřte, že váš repozitář rulesety umí.** Na bezplatném plánu GitHubu fungují rulesety jen ve veřejných repozitářích, soukromý repozitář potřebuje plán Pro (je ve studentském balíčku GitHub Education) nebo Team. Když import nejde, dejte vědět guildě: ochranu větví pak nahrazuje jen domluva v týmu a kontroly v CI, které merge samy nezablokují.

1. Před aktivací pravidel připravte větve `main` a `dev` a v obou nastavte `.github/CODEOWNERS` podle šablony [`CODEOWNERS`](CODEOWNERS). Pokud má být schválení od code ownera povinné pro každý PR, pokryjte všechny soubory, například výchozím pravidlem `* @uzivatel`, kde má uvedený uživatel právo zápisu do repozitáře. Určete alespoň dva code ownery, jinak autor posledního pushe nemá, kdo by mu PR schválil.
2. V cílovém repozitáři otevřete **Settings → Rules → Rulesets → New ruleset → Import a ruleset**. Nahrajte každý JSON samostatně, zkontrolujte cílové větve a pravidla uložte. Šablony mají nastavený stav **Active**, takže po uložení začnou platit.

### Povinné kontroly v rulesetu pro `main`

Ruleset pro `main` vyžaduje jedinou kontrolu `guild / Výsledek` z [`pr_check.yaml`](pr_check.yaml). Ta selže, když selhala kterákoli kontrola guildy: tajné klíče, lint, název PR (při `enforce-pr-title: true`, výchozí stav), zprávy commitů (jen při `enforce-commit-messages: true`), standardy Fabricu (jen při `enforce-fabric-standards: true`), klasifikace sloupců (jen při `enforce-classification: true`) nebo zdrojová větev PR. PR do `main` pak nejde sloučit. Kontroly hlídají jen nový kód: gitleaks commity z PR, ruff soubory změněné v PR. Starý kód v nezměněných souborech merge nezablokuje.

**Ruleset pro `main` importujte až ve chvíli, kdy je `pr_check.yaml` v `dev` a kontroly v PR běží.** Jinak se kontrola `guild / Výsledek` nikdy neohlásí a žádný PR do `main` nepůjde sloučit. Job `guild` v `pr_check.yaml` nepřejmenovávejte, název kontroly by přestal sedět. Kontroly z pushe do `dev` se jmenují `guild-push / …` a ruleset je nevyžaduje.
