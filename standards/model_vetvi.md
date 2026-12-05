# Model větví

Repozitář má dvě trvalé větve. **Do `main` se nikdy necommituje přímo, změny se tam dostávají jen přes Pull Request z `dev`.**

| Větev | Účel | Kdo do ní píše |
| --- | --- | --- |
| `main` | Schválený stav, odevzdávané milníky | jen merge PR z `dev` |
| `dev` | Pracovní stav, napojený na workspace DEV ve Fabricu (složka `fabric/`) | commity z Fabricu, menší úpravy dokumentace |

## Jak se pracuje

1. **Fabric položky** (notebooky, pipeline, Copy joby, lakehouse) se upravují ve workspace DEV a commitují přes panel Source control. Commit jde rovnou do `dev`.
2. **README, dokumentace a CI** se upravují na GitHubu nebo lokálně. Menší úprava může jít přímo do `dev`. Větší změna jde přes krátkodobou větev z `dev` (`docs/<popis>`, `ci/<popis>`) a PR zpět do `dev`.
3. **Hotový krok** se předá Pull Requestem z `dev` do `main`. Schvaluje ho jiný člen týmu než autor. Slučuje se přes **Create a merge commit**.
4. Větev **`dev` se po merge nemaže.**

## Pravidla

- Před commitem ve Fabricu klikněte v Source control na **Update**, ať pracujete s aktuálním `dev`. Postup s rozpracovanými změnami je [níže](#update-ve-fabricu-když-mám-rozpracované-změny).
- PR do `main` jde vždy z `dev`. Hlídá to kontrola **Zdrojová větev PR do main** v CI. Merge zablokuje, když má tým naimportovaný ruleset pro `main` ze [šablon](../templates/README.md).
- Workspace DEV je k Gitu připojený do složky **`fabric/`** v kořeni repozitáře (*Workspace settings → Git integration*, pole *Git folder*: `fabric`). Na tuto složku počítá výchozí konfigurace ruffu v CI i šablona `CODEOWNERS`. Mimo `fabric/` je jen dokumentace a CI.
- Na jedné položce ve Fabricu nepracují dva lidé současně. Kdo na čem pracuje, si řekněte předem.
- Krátkodobé větve žijí nejvýš pár dní a po merge se mažou.
- Historie `main` se nikdy nepřepisuje. Historie `dev` se přepisuje jen při opravě zpráv commitů podle [postupu níže](#oprava-zprávy-commitu-v-dev), jinak žádný `force push`.

## Releasy

Odevzdaný milník se na `main` označí tagem a releasem na GitHubu: `milnik-1`, `milnik-2`, …

## Když se něco pokazí

- **Chyba v `main`:** oprava se udělá v `dev` a do `main` jde dalším PR. Do `main` se nic neopravuje přímo.
- **Konflikt při Update ve Fabricu:** nepřepisujte cizí změny. Domluvte se s autorem druhé změny, kterou verzi ponechat, a postupujte podle návodu níže.

## Když CI najde tajný klíč

Kontrola při pushi do `dev` únik **nezastaví, jen ho nahlásí**. Commit je v tu chvíli už na GitHubu a klíč zůstává v historii, i když ho ze souboru smažete. Kvůli klíči se historie nepřepisuje: klíč už unikl a ochrání vás jen jeho zneplatnění.

1. **Klíč hned zneplatněte** a vygenerujte nový (u služby, která ho vydala). Je to první krok, ne poslední.
2. Nový klíč do repozitáře nedávejte. Uložte ho do Fabric connection a z kódu ho odstraňte dalším commitem.
3. Do `.gitleaksignore` v kořeni repozitáře přidejte fingerprint nálezu (je v souhrnu kontroly ve sloupci *Fingerprint*) a nad něj komentář `#` s datem zneplatnění klíče. Jinak zůstane PR z `dev` do `main` červený.
4. Změnu `.gitleaksignore` zkontroluje schvalovatel PR z `dev` do `main` (code owner). Do souboru nepatří nic, co nebylo zneplatněno.
5. Dejte vědět týmu a guildě (issue v repozitáři guildy, bez hodnoty klíče).

## Oprava zprávy commitu v `dev`

CI kontroluje zprávy commitů při každém pushi do `dev` a v každém PR. Commit se zprávou mimo [konvenci](commit.md) zablokuje PR z `dev` do `main`, dokud ho neopravíte. Opravuje se jen zpráva, obsah commitů zůstává stejný. Opravují se jen commity, které ještě nejsou v `main`. Commity v `main` se nepřepisují a CI je už znovu nekontroluje.

Opravu může udělat kdokoli z týmu, ruleset pro `dev` force push nebrání. Přepisovat `dev` jinak než podle tohoto postupu je ale zakázané. Opravujte hned, jak kontrola při pushi do `dev` zčervená. Dokud je chybný commit poslední, stačí jeden příkaz.

1. **Domluvte se v týmu.** Všichni ve workspace commitnou rozpracované položky a do konce opravy nikdo necommituje.
2. Stáhněte aktuální `dev`. `reset --hard` zahodí necommitnuté změny ve vašem lokálním klonu, uložte si je předem.
   ```bash
   git fetch origin
   git switch dev
   git reset --hard origin/dev
   ```
3. Opravte zprávu:
   - **Chybný je poslední commit:** `git commit --amend -m "oblast: popis"`
   - **Chybný je starší commit:** `git rebase -i --rebase-merges origin/main`. V editoru u chybných commitů přepište `pick` na `reword` a nic jiného neměňte (žádný `squash`, `drop`, `edit` ani přesouvání řádků). Po uložení Git postupně otevře zprávy k opravě. `--rebase-merges` zachová merge commity z PR do `dev`.
4. Ověřte, že se změnily jen zprávy: `git diff origin/dev dev` nesmí nic vypsat.
5. Pošlete opravu: `git push --force-with-lease origin dev`. Když mezitím někdo do `dev` pushnul, push se odmítne. Začněte pak znovu od kroku 2.
6. Ve Fabricu otevřete **Source control** a dejte **Update all**. Workspace se srovná s opravenou větví.
7. Ostatní členové s lokálním klonem si `dev` stáhnou znovu: `git fetch origin`, `git switch dev`, `git reset --hard origin/dev`.
8. Otevřený PR z `dev` do `main` se aktualizuje sám a kontroly se spustí znovu. Oprava je nový push, PR proto musí znovu schválit někdo jiný než ten, kdo opravu pushnul.

## Update ve Fabricu, když mám rozpracované změny

Když do `dev` přibude commit mimo váš workspace (merge PR z `docs/…`, úprava na GitHubu), objeví se v panelu **Source control** v sekci **Updates** a **Commit** je vypnutý, dokud neuděláte Update. Update stáhne vždy celou větev, jednotlivé položky vybrat nejde.

1. V **Source control → Changes** si najděte své rozpracované položky. Workspace je sdílený: cizí změny necommitujte ani nevracejte (**Undo**).
2. **Vaše položka v Updates není:** **Updates → Update all → Update**. Stáhnou se položky změněné v `dev`, vaše změny zůstanou jako *Uncommitted*.
3. **Vaše položka je ve stavu *Conflict*** (změnila se ve workspace i v `dev`): nejdřív si práci zazálohujte, u notebooku třeba exportem do `.ipynb`. Pak **Update all → Resolve conflicts**, u položky zvolte jednu z možností a potvrďte tlačítkem **Merge**:
   - **Accept incoming changes**: ve workspace bude verze z `dev`, vaše změny se přepíšou. Znovu je zapracujte ze zálohy.
   - **Keep current content**: zůstane vaše verze jako *Uncommitted* a dalším commitem přepíše změnu v `dev`. Jen po domluvě s autorem změny v `dev`.
4. Po Update commitněte jen své položky podle [konvence](commit.md).
5. Workspace kvůli konfliktu neodpojujte od Gitu, opětovné připojení přepíše obsah celého workspace nebo větve.
