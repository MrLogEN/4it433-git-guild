# Pokyny pro AI agenty

Tento repozitář patří guildě Git, CI/CD a governance předmětu 4it433. Obsahuje závazná pravidla pro práci týmů v MS Fabric a na GitHubu, šablony rulesetů a reusable workflow s kontrolami pro Pull Requesty.

## Kde jsou pravidla

Závazná jsou jen pravidla ve složce `standards/` na větvi `main`. Než něco commitneš, pojmenuješ nebo navrhneš, přečti si příslušný soubor. Shrnutí níže je jen orientační, při rozporu platí soubor ve `standards/`.

| Soubor | Kdy ho číst |
| --- | --- |
| `standards/commit.md` | před každým commitem a před založením PR |
| `standards/model_vetvi.md` | před prací s větvemi, PR a releasy |
| `standards/pojmenovani_tabulek.md` | při pojmenování položky ve Fabricu, tabulky nebo sloupce |
| `standards/bronze.md` | při změně ingestu, `meta.sources`, `meta.run_log` a šablon Bronze |
| `standards/silver.md` | při změně šablon Silver, pravidel DQ a datového modelu |
| `standards/governance.md` | při práci s osobními údaji, klasifikací sloupců, tajemstvími a logy |
| `templates/README.md` | při práci s rulesety a se vzorovými notebooky |
| `README.md` | jak týmy zapojí kontroly do svého repozitáře |

## Nejdůležitější pravidla

- **Commit zprávy** mají tvar `oblast(předmět)!: popis`. Oblasti: `ingest`, `bronze`, `silver`, `dq`, `gov`, `explore`, `sablony`, `ci`, `infra`, `docs`, `milnik`. Popis je česky s diakritikou, začíná malým písmenem a podstatným jménem děje (`přidání`, `oprava`, `úprava`), nemá tečku na konci. Celý první řádek má nejvýš 72 znaků. Jedna oblast na commit.
- **Názvy PR** mají stejný formát jako commit zprávy.
- **Větve:** `main` je schválený stav, `dev` pracovní. Do `main` se nikdy necommituje přímo, jen přes PR z `dev`. Krátkodobé větve pojmenuj `docs/<popis>` nebo `ci/<popis>` a veď je z `dev` zpět do `dev`. Historii `main` a `dev` nikdy nepřepisuj (žádný force push).
- **Pojmenování:** vše `snake_case`, malými písmeny, bez diakritiky. Položky mají prefixy `lh_`, `nb_`, `pl_`, `cj_`, `env_`, notebooky na průzkum dat `nb_explore_`. Tabulky leží ve schématech `bronze`, `silver`, `meta` bez prefixu vrstvy v názvu (`bronze.cestujici`), karanténa ve schématu své vrstvy s prefixem `quarantine_` (`silver.quarantine_cestujici`). Technické sloupce začínají podtržítkem (`_source`, `_ingested_at`, `_run_id`).
- **Žádná tajemství ani data v repozitáři:** tokeny, hesla a klíče nepatří do kódu ani do commitů. Data (`*.parquet`, `*.csv`, výstupy) se do Gitu necommitují.

## Struktura repozitáře

| Cesta | Obsah |
| --- | --- |
| `standards/` | závazná pravidla |
| `templates/` | soubory, které si týmy kopírují: rulesety (`*.json`), volající workflow `pr_check.yaml`, šablona PR, šablona `CODEOWNERS`, `AGENTS.md` a `CLAUDE.md` pro agenty týmů. Tyto pokyny neplatí pro práci v tomto repozitáři. Při změně standardu je ale aktualizuj taky |
| `.github/workflows/pr_check.yaml` | reusable workflow (`on: workflow_call`) s kontrolami. Týmy ho volají přes `templates/pr_check.yaml` |
| `ci/` | Python skripty a výchozí `ruff.toml`, které reusable workflow spouští. Workflow si je stahuje ze stejného commitu, ve kterém je samo (`job.workflow_sha`), takže skript a workflow mají vždy stejnou verzi. Logiku kontrol piš sem, ne do YAML |

## Při úpravách v tomto repozitáři

- Dokumentaci piš česky, stručně a konkrétně, ve stylu stávajících souborů ve `standards/`.
- Změna pravidla musí být ve všech místech, která ho používají. Například pravidla commit zpráv jsou v `standards/commit.md`, v `ci/commit_messages.py` a ve shrnutí v `templates/AGENTS.md`.
- Reusable workflow volají týmové repozitáře přes tag `@v3`. Změna v `.github/workflows/pr_check.yaml` se k týmům dostane až po posunutí tagu `v3` na nový commit v `main`, pak u všech najednou. Nepřidávej povinné vstupy a nepřejmenovávej existující, rozbilo by to týmům CI. Nekompatibilní změna patří pod nový tag (`v4`). Tag sám neposouvej, to rozhoduje guilda. Job `Výsledek` (`guild / Výsledek`) vyžaduje ruleset v týmových repozitářích: nepřejmenovávej ho a novou kontrolu přidej do jeho `needs` a do tabulky názvů v něm.
- Do `standards/` a do pokynů pro agenty piš jen pravidla, která guilda schválila. Když si nejsi jistý, jestli je pravidlo domluvené, zeptej se, místo abys ho vymýšlel.
