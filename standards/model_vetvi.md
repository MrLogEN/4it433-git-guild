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

- Před commitem ve Fabricu klikněte v Source control na **Update**, ať pracujete s aktuálním `dev`.
- Na jedné položce ve Fabricu nepracují dva lidé současně. Kdo na čem pracuje, si řekněte předem.
- Krátkodobé větve žijí nejvýš pár dní a po merge se mažou.
- Historie `dev` a `main` se nepřepisuje (žádný `force push`).

## Releasy

Odevzdaný milník se na `main` označí tagem a releasem na GitHubu: `milnik-1`, `milnik-2`, …

## Když se něco pokazí

- **Chyba v `main`:** oprava se udělá v `dev` a do `main` jde dalším PR. Do `main` se nic neopravuje přímo.
- **Konflikt při Update ve Fabricu:** nepřepisujte cizí změny. Domluvte se s autorem druhé změny, kterou verzi ponechat.
