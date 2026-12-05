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

Šablona pro `main` vyžaduje schválení od code ownera a schválení posledního pushnutí, které změnilo obsah PR, někým jiným než jeho autorem. Jedno schválení může splnit obě podmínky, pokud ho po posledním pushnutí udělí code owner, který tento push neprovedl.

### Import do cílového repozitáře

**Nejdřív ověřte, že váš repozitář rulesety umí.** Na bezplatném plánu GitHubu fungují rulesety jen ve veřejných repozitářích, soukromý repozitář potřebuje plán Pro (je ve studentském balíčku GitHub Education) nebo Team. Když import nejde, dejte vědět guildě: ochranu větví pak nahrazuje jen domluva v týmu a kontroly v CI, které merge samy nezablokují.

1. Před aktivací pravidel připravte větve `main` a `dev` a v obou nastavte `.github/CODEOWNERS` podle šablony [`CODEOWNERS`](CODEOWNERS). Pokud má být schválení od code ownera povinné pro každý PR, pokryjte všechny soubory, například výchozím pravidlem `* @uzivatel`, kde má uvedený uživatel právo zápisu do repozitáře. Určete alespoň dva code ownery, jinak autor posledního pushe nemá, kdo by mu PR schválil.
2. V cílovém repozitáři otevřete **Settings → Rules → Rulesets → New ruleset → Import a ruleset**. Nahrajte každý JSON samostatně, zkontrolujte cílové větve a pravidla uložte. Šablony mají nastavený stav **Active**, takže po uložení začnou platit.

### Povinné kontroly v rulesetu pro `main`

Ruleset pro `main` vyžaduje jedinou kontrolu `guild / Výsledek` z [`pr_check.yaml`](pr_check.yaml). Ta selže, když selhala kterákoli kontrola guildy: tajné klíče, lint, název PR (při `enforce-pr-title: true`, výchozí stav), zprávy commitů (při `enforce-commit-messages: true`, výchozí stav) nebo zdrojová větev PR. PR do `main` pak nejde sloučit. Kontroly hlídají jen nový kód: gitleaks commity z PR, ruff soubory změněné v PR. Starý kód v nezměněných souborech merge nezablokuje.

**Ruleset pro `main` importujte až ve chvíli, kdy je `pr_check.yaml` v `dev` a kontroly v PR běží.** Jinak se kontrola `guild / Výsledek` nikdy neohlásí a žádný PR do `main` nepůjde sloučit. Job `guild` v `pr_check.yaml` nepřejmenovávejte, název kontroly by přestal sedět. Kontroly z pushe do `dev` se jmenují `guild-push / …` a ruleset je nevyžaduje.
