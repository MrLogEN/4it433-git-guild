# Šablony pravidel pro GitHub

## Vysvětlení

Rulesety odpovídají [modelu větví](../standards/model_vetvi.md): commity z Fabricu i menší úpravy jdou **rovnou do `dev`**, do `main` se změny dostávají jen přes schválený pull request (PR) z `dev`.

| Šablona | Co vynucuje |
| --- | --- |
| [`main-protection.json`](main-protection.json) | Blokuje force push do `main` a smazání větve a vyžaduje schválený PR pro změny. |
| [`dev-protection.json`](dev-protection.json) | Blokuje force push do `dev` a smazání větve. PR nevyžaduje, aby šlo commitovat z Fabricu přes Source control. |
| [`commit-message-format.json`](commit-message-format.json) | Kontroluje první řádek zpráv commitů na všech větvích. Vyžaduje, aby cílový repozitář podporoval **Restrict commit metadata**. |

Další soubory pro týmové repozitáře (postup zapojení je v [hlavním README](../README.md#zapojení-kontrol-do-týmového-repozitáře)):

| Soubor | Kam ho dát | K čemu |
| --- | --- | --- |
| [`pr_check.yaml`](pr_check.yaml) | `.github/workflows/pr_check.yaml` | Spouští kontroly guildy u každého PR |
| [`pull_request_template.md`](pull_request_template.md) | `.github/pull_request_template.md` | Šablona popisu PR s checklistem |
| [`AGENTS.md`](AGENTS.md), [`CLAUDE.md`](CLAUDE.md) | kořen repozitáře | Pokyny pro AI asistenty podle pravidel guildy |

Šablona pro `main` vyžaduje schválení od code ownera a schválení posledního pushnutí, které změnilo obsah PR, někým jiným než jeho autorem. Jedno schválení může splnit obě podmínky, pokud ho po posledním pushnutí udělí code owner, který tento push neprovedl.

### Formát zpráv commitů

Ruleset kontroluje jen **první řádek** zprávy, tělo pod ním je volné. Merge commity (`Merge …`) a revert commity (`Revert "…"`) pouští bez kontroly, stejně jako CI.

```regex
^(?:Merge |Revert "|(ingest|bronze|silver|dq|gov|explore|sablony|ci|infra|docs|milnik)(\([a-z0-9_-]+\))?!?: \S.{0,70}(?:\n|$))
```

Platné příklady: `docs: upřesnění pravidel`, `silver(model_1)!: změna schématu` a jakákoli z nich s tělem odděleným prázdným řádkem. Po `: ` musí popis začínat znakem jiným než bílý znak a může mít nejvýše 71 znaků. Pro první řádek platí stejný regulární výraz jako v [konvenci commit zpráv](../standards/commit.md#kontrola-v-ci).

### Import do cílového repozitáře

1. Před aktivací pravidel připrav větve `main` a `dev` a v obou nastav `.github/CODEOWNERS`. Pokud má být schválení od code ownera povinné pro každý PR, pokryj všechny soubory, například výchozím pravidlem `* @uzivatel`, kde má uvedený uživatel právo zápisu do repozitáře. Praktické je určit alespoň dva code ownery, aby mohl schválit i někdo jiný, když jeden z nich změny připravuje.
2. V cílovém repozitáři otevři **Settings → Rules → Rulesets → New ruleset → Import a ruleset**. Nahraj každý JSON samostatně, zkontroluj cílové větve a pravidla ulož. Šablony mají nastavený stav **Active**, takže po uložení začnou platit.

Ruleset pro `main` kontroluje cílovou větev PR. Pokud má být `dev` jediným povoleným zdrojem PR do `main`, přidej samostatnou povinnou kontrolu zdrojové větve.
