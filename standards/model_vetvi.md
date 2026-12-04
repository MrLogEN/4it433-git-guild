# Model větví

Repozitář má dvě trvalé větve. **Do `main` se nikdy necommituje přímo, změny se tam dostávají jen přes Pull Request z `dev`.**

| Větev | Účel | Kdo do ní píše |
| --- | --- | --- |
| `main` | Schválený stav, odevzdávané milníky | jen merge PR z `dev` |
| `dev` | Pracovní stav, napojený na workspace DEV ve Fabricu | commity z Fabricu, menší úpravy dokumentace |

## Jak se pracuje

1. **Fabric položky** (notebooky, pipeline, Copy joby, lakehouse) se upravují ve workspace DEV a commitují přes panel Source control. Commit jde rovnou do `dev`.
2. **README, dokumentace a CI** se upravují na GitHubu nebo lokálně. Menší úprava může jít přímo do `dev`. Větší změna jde přes krátkodobou větev z `dev` (`docs/<popis>`, `ci/<popis>`) a PR zpět do `dev`.
3. **Hotový krok** se předá Pull Requestem z `dev` do `main`. Schvaluje ho jiný člen týmu než autor. Slučuje se přes **Create a merge commit**.
4. Větev **`dev` se po merge nemaže.**

## Pravidla

- Před commitem ve Fabricu klikněte v Source control na **Update**, ať pracujete s aktuálním `dev`. Postup s rozpracovanými změnami je [níže](#update-ve-fabricu-když-mám-rozpracované-změny).
- PR do `main` jde vždy z `dev`. Hlídá to kontrola **Zdrojová větev PR do main** v CI. Merge zablokuje, jen když ji tým nastaví v rulesetu pro `main` jako povinnou, viz [šablony](../templates/README.md).
- Na jedné položce ve Fabricu nepracují dva lidé současně. Kdo na čem pracuje, si řekněte předem.
- Krátkodobé větve žijí nejvýš pár dní a po merge se mažou.
- Historie `dev` a `main` se nepřepisuje (žádný `force push`).

## Releasy

Odevzdaný milník se na `main` označí tagem a releasem na GitHubu: `milnik-1`, `milnik-2`, …

## Když se něco pokazí

- **Chyba v `main`:** oprava se udělá v `dev` a do `main` jde dalším PR. Do `main` se nic neopravuje přímo.
- **Konflikt při Update ve Fabricu:** nepřepisujte cizí změny. Domluvte se s autorem druhé změny, kterou verzi ponechat, a postupujte podle návodu níže.

## Když CI najde tajný klíč

Kontrola při pushi do `dev` únik **nezastaví, jen ho nahlásí**. Commit je v tu chvíli už na GitHubu a klíč zůstává v historii, i když ho ze souboru smažete. Historie `dev` se nepřepisuje.

1. **Klíč hned zneplatněte** a vygenerujte nový (u služby, která ho vydala). Je to první krok, ne poslední.
2. Nový klíč do repozitáře nedávejte. Uložte ho do Fabric connection a z kódu ho odstraňte dalším commitem.
3. Do `.gitleaksignore` v kořeni repozitáře přidejte fingerprint nálezu (je v souhrnu kontroly ve sloupci *Fingerprint*) a nad něj komentář `#` s datem zneplatnění klíče. Jinak zůstane PR z `dev` do `main` červený.
4. Změnu `.gitleaksignore` zkontroluje schvalovatel PR z `dev` do `main` (code owner). Do souboru nepatří nic, co nebylo zneplatněno.
5. Dejte vědět týmu a guildě (issue v repozitáři guildy, bez hodnoty klíče).

## Update ve Fabricu, když mám rozpracované změny

Když do `dev` přibude commit mimo váš workspace (merge PR z `docs/…`, úprava na GitHubu), objeví se v panelu **Source control** v sekci **Updates** a **Commit** je vypnutý, dokud neuděláte Update. Update stáhne vždy celou větev, jednotlivé položky vybrat nejde.

1. V **Source control → Changes** si najděte své rozpracované položky. Workspace je sdílený: cizí změny necommitujte ani nevracejte (**Undo**).
2. **Vaše položka v Updates není:** **Updates → Update all → Update**. Stáhnou se položky změněné v `dev`, vaše změny zůstanou jako *Uncommitted*.
3. **Vaše položka je ve stavu *Conflict*** (změnila se ve workspace i v `dev`): nejdřív si práci zazálohujte, u notebooku třeba exportem do `.ipynb`. Pak **Update all → Resolve conflicts**, u položky zvolte jednu z možností a potvrďte tlačítkem **Merge**:
   - **Accept incoming changes**: ve workspace bude verze z `dev`, vaše změny se přepíšou. Znovu je zapracujte ze zálohy.
   - **Keep current content**: zůstane vaše verze jako *Uncommitted* a dalším commitem přepíše změnu v `dev`. Jen po domluvě s autorem změny v `dev`.
4. Po Update commitněte jen své položky podle [konvence](commit.md).
5. Workspace kvůli konfliktu neodpojujte od Gitu, opětovné připojení přepíše obsah celého workspace nebo větve.
