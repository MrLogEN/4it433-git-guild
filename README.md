# Pravidla práce na GitHubu
Závazná pravidla pro studenty předmětu 4IT433 při práci v MS Fabric a na GitHubu.

## Platnost
Platná jsou pouze pravidla, která jsou ve větvi `main` ve složce `standards/`.

| Standard | Obsah |
| --- | --- |
| [`standards/commit.md`](standards/commit.md) | Formát commit zpráv a názvů PR |
| [`standards/model_vetvi.md`](standards/model_vetvi.md) | Větve `main` a `dev`, Pull Requesty, releasy, Update ve Fabricu |
| [`standards/pojmenovani_tabulek.md`](standards/pojmenovani_tabulek.md) | Názvy položek ve Fabricu, tabulek a sloupců |
| [`standards/bronze.md`](standards/bronze.md) | Zdroje, ingest a vrstva Bronze |
| [`standards/silver.md`](standards/silver.md) | Vrstva Silver: pravidla, datový model, katalog tabulek a pravidla datové kvality |
| [`standards/governance.md`](standards/governance.md) | Klasifikace sloupců, přístupy, tajemství a logy |

## Zapojení kontrol do týmového repozitáře

Kontroly běží v GitHub Actions při každém Pull Requestu do `main` a `dev`. Kontrola tajných klíčů a zpráv commitů běží navíc při každém pushi do `dev`, protože commity z Fabricu jdou do `dev` bez PR. Logika kontrol je jen v tomto repozitáři. Váš repozitář ji volá jedním krátkým souborem přes tag `v3`. Tag `v3` je posouvaný: když guilda opraví nebo vylepší kontroly tak, že nic nerozbije, přesune `v3` na novou verzi a váš repozitář ji použije od dalšího běhu bez úprav. Změnu, která by vám rozbila CI, vydá guilda pod novým tagem (`v4`) a oznámí ji, přejdete na ni úpravou `pr_check.yaml`. Změnu v tom, kdy se kontroly spouštějí, ale dostanete jen tak, že si `pr_check.yaml` zkopírujete znovu.

1. Zkopírujte soubor [`templates/pr_check.yaml`](templates/pr_check.yaml) do svého repozitáře **přesně do umístění `.github/workflows/pr_check.yaml`**. Neměňte v něm nic kromě nastavení popsaného níže.
2. Commitněte ho do `dev` se zprávou `ci: zapojení kontrol guildy` a pošlete PR do `main`.
3. V PR na záložce **Checks** ověřte, že se kontroly spustily.
4. Zkopírujte [`templates/AGENTS.md`](templates/AGENTS.md) a [`templates/CLAUDE.md`](templates/CLAUDE.md) do kořene svého repozitáře. AI asistenti (Claude Code, Codex, Copilot, Cursor) z nich poznají pravidla guildy a budou je dodržovat. Pravidla specifická pro váš tým můžete do `AGENTS.md` dopsat.
5. Doporučujeme naimportovat i rulesety pro ochranu větví a šablonu PR, viz [`templates/README.md`](templates/README.md). Ruleset pro `main` naimportujte **až po kroku 3**, kdy kontroly v PR běží. Vyžaduje je, takže bez nich by žádný PR do `main` nešel sloučit. Soukromý repozitář na bezplatném plánu GitHubu rulesety nepodporuje, potřebuje plán Pro (je ve studentském balíčku GitHub Education).

Co se kontroluje:

| Kontrola | Co hlídá |
| --- | --- |
| Tajné klíče (gitleaks) | Tokeny, hesla a klíče v kódu i v historii. V PR commity z PR, při pushi do `dev` nové commity |
| Lint (ruff) | Chyby v Python kódu a v noteboocích (`notebook-content.py`). Jen v souborech, které PR přidal nebo změnil, celý soubor |
| Zprávy commitů | Název PR a zprávy commitů podle [konvence](standards/commit.md) |
| Zdrojová větev PR do main | PR do `main` jde jen z `dev` podle [modelu větví](standards/model_vetvi.md) |
| Standardy Fabricu | V souborech, které PR přidal nebo změnil: názvy položek Fabricu (`lh_`, `nb_`, `pl_`, `cj_`, `env_`) a tabulek (`bronze.`, `silver.`, `meta.`) podle [konvence](standards/pojmenovani_tabulek.md), zápis do jiného schématu (`dbo.`), Spark v noteboocích. U notebooků se čte jen kód, komentáře a docstringy ne. Dále `run_id` v parametrech notebooků `nb_ingest_*`, v `nb_silver_*` připojení ke zdroji (`requests`, `pyodbc`, `sql_connection` apod.) a instalaci knihoven (`%pip`) podle [standardu Silver, kap. 8](standards/silver.md#8-notebook-a-běh), datové soubory (`*.parquet`, `*.csv`) v repozitáři |
| Povinné sekce README | Nadpisy `## …` povinných sekcí v `README.md` podle [seznamu T7](https://github.com/MrLogEN/4it433-git-guild/issues/9). Kontroluje se jen přítomnost nadpisu, ne obsah, a to při každém PR |
| Klasifikace sloupců | Klasifikační soubory `docs/klasifikace/<tabulka>.yml`, které PR přidal nebo změnil, podle [governance, sekce 1](standards/governance.md): třída a metoda u každého sloupce, podtyp a zákaz `keep` u `personal`, `target` a `domain` podle metody jako text, názvy malými písmeny (sloupce Bronze smí mít diakritiku ze zdroje), duplicitní klíče v YAML |
| Výsledek | Souhrn všech kontrol v jedné tabulce. Selže, když selhala kterákoli kontrola výše. Tuto jedinou kontrolu vyžaduje ruleset pro `main` |

Výsledky najdete na dvou místech:

- **Anotace v PR:** chyby z gitleaks a ruffu se ukážou přímo u konkrétního řádku na záložce **Files changed**. GitHub zobrazí nejvýš 10 anotací na krok, zbytek je v souhrnu.
- **Souhrn jobu:** na záložce **Checks** (nebo v detailu běhu v **Actions**) je pro každou kontrolu tabulka nebo výpis všech nálezů.

Kontrola tajných klíčů při pushi do `dev` únik jen nahlásí, klíč je v tu chvíli už v historii. Postup je v [modelu větví](standards/model_vetvi.md#když-ci-najde-tajný-klíč).

Když kontrola neprojde, PR dostane červený křížek. S rulesetem pro `main` pak PR do `main` nejde sloučit, dokud kontroly neprojdou. Chyby opravte dalším commitem do stejné větve, kontroly se spustí znovu.

**Přechod z `v2` na `v3`:** v `.github/workflows/pr_check.yaml` přepište u obou jobů `@v2` na `@v3`. Standardy Fabricu, povinné sekce README a klasifikace sloupců, které ve `v2` jen varují, ve `v3` PR zablokují. Nejdřív proto opravte varování z posledního PR a doplňte do `README.md` všechny povinné sekce.

Nastavení v `pr_check.yaml`:

- `enforce-pr-title` je v šabloně `true`: název PR mimo konvenci kontrolu shodí. Opravíte ho přejmenováním PR, kontroly se spustí znovu.
- `enforce-readme-sections` je výchozí `true`: chybějící sekce README kontrolu shodí. Kontroluje se celý `README.md` při každém PR, i když ho PR nemění.
- `enforce-commit-messages` je v šabloně `true`: zpráva commitu mimo [konvenci](standards/commit.md) kontrolu shodí a PR do `main` nepůjde sloučit. Kontrola běží i při pushi do `dev`, takže chybu uvidíte hned po commitu. Opravu popisuje [model větví](standards/model_vetvi.md#oprava-zprávy-commitu-v-dev).
- `enforce-fabric-standards` je výchozí `true`: porušení standardů Fabricu v souborech změněných v PR kontrolu shodí.
- `enforce-classification` je výchozí `true`: chyba v klasifikačním souboru změněném v PR kontrolu shodí.
- Vlastní nastavení ruffu dáte do `ruff.toml` v kořeni repozitáře. Bez něj se použije výchozí konfigurace guildy.

## Navrhování změn
Změny navrhují squady pull requestem do tohoto repozitáře. Podrobnosti upřesníme.
