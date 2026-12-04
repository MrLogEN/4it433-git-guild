# Pravidla práce na GitHubu
Závazná pravidla pro studenty předmětu 4IT433 při práci v MS Fabric a na GitHubu.

## Platnost
Platná jsou pouze pravidla, která jsou ve větvi `main` ve složce `standards/`. Složka `dpp-silver-standard/` je návrh guildy Silver a závazná není.

| Standard | Obsah |
| --- | --- |
| [`standards/commit.md`](standards/commit.md) | Formát commit zpráv a názvů PR |
| [`standards/model_vetvi.md`](standards/model_vetvi.md) | Větve `main` a `dev`, Pull Requesty, releasy, Update ve Fabricu |
| [`standards/pojmenovani_tabulek.md`](standards/pojmenovani_tabulek.md) | Názvy položek ve Fabricu, tabulek a sloupců |

## Zapojení kontrol do týmového repozitáře

Kontroly běží v GitHub Actions při každém Pull Requestu do `main` a `dev`. Kontrola tajných klíčů běží navíc při každém pushi do `dev`, protože commity z Fabricu jdou do `dev` bez PR. Logika kontrol je jen v tomto repozitáři. Váš repozitář ji volá jedním krátkým souborem, takže opravy kontrol dostanete automaticky. Změnu v tom, kdy se kontroly spouštějí, ale dostanete jen tak, že si `pr_check.yaml` zkopírujete znovu.

1. Zkopírujte soubor [`templates/pr_check.yaml`](templates/pr_check.yaml) do svého repozitáře **přesně do umístění `.github/workflows/pr_check.yaml`**. Neměňte v něm nic kromě nastavení popsaného níže.
2. Commitněte ho do `dev` se zprávou `ci: zapojení kontrol guildy` a pošlete PR do `main`.
3. V PR na záložce **Checks** ověřte, že se kontroly spustily.
4. Zkopírujte [`templates/AGENTS.md`](templates/AGENTS.md) a [`templates/CLAUDE.md`](templates/CLAUDE.md) do kořene svého repozitáře. AI asistenti (Claude Code, Codex, Copilot, Cursor) z nich poznají pravidla guildy a budou je dodržovat. Pravidla specifická pro váš tým můžete do `AGENTS.md` dopsat.
5. Doporučujeme naimportovat i rulesety pro ochranu větví a šablonu PR, viz [`templates/README.md`](templates/README.md).

Co se kontroluje:

| Kontrola | Co hlídá |
| --- | --- |
| Tajné klíče (gitleaks) | Tokeny, hesla a klíče v kódu i v historii. V PR commity z PR, při pushi do `dev` nové commity |
| Lint (ruff) | Chyby v Python kódu a v noteboocích (`notebook-content.py`) |
| Zprávy commitů | Název PR a zprávy commitů podle [konvence](standards/commit.md) |
| Zdrojová větev PR do main | PR do `main` jde jen z `dev` podle [modelu větví](standards/model_vetvi.md) |

Výsledky najdete na dvou místech:

- **Anotace v PR:** chyby z gitleaks a ruffu se ukážou přímo u konkrétního řádku na záložce **Files changed**. GitHub zobrazí nejvýš 10 anotací na krok, zbytek je v souhrnu.
- **Souhrn jobu:** na záložce **Checks** (nebo v detailu běhu v **Actions**) je pro každou kontrolu tabulka nebo výpis všech nálezů.

Kontrola tajných klíčů při pushi do `dev` únik jen nahlásí, klíč je v tu chvíli už v historii. Postup je v [modelu větví](standards/model_vetvi.md#když-ci-najde-tajný-klíč).

Když kontrola neprojde, PR dostane červený křížek. Chyby opravte dalším commitem do stejné větve, kontroly se spustí znovu.

Nastavení v `pr_check.yaml`:

- `enforce-commit-messages` je v šabloně `false`: zpráva mimo konvenci zatím jen vyvolá varování a kontrola projde. V začátcích dodržení konvence nevynucujeme. V budoucnu bude dodržování konvence povinné a hodnota se změní na `true`, takže kvůli zprávě mimo konvenci kontrola selže. Pište proto zprávy podle [konvence](standards/commit.md) už teď.
- Vlastní nastavení ruffu dáte do `ruff.toml` v kořeni repozitáře. Bez něj se použije výchozí konfigurace guildy.

## Navrhování změn
Změny navrhují squady pull requestem do tohoto repozitáře. Podrobnosti upřesníme.
