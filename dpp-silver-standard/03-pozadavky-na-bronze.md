# Požadavky na vrstvu Bronze

„Existující” = požadavek je v zadání, „Odvozený” = vychází z pravidel [standardu Silver](01-definice-standardu.md).

| Požadavek | Zdroj dat | Zdůvodnění | Stav |
| --- | --- | --- | --- |
| Technické sloupce `_source`, `_ingested_at`, `_run_id` na každém řádku | všechny | Lineage, deduplikace, vazba na log běhu | Existující; v Bronze týmu 09 je jen `_loaded_at`. Pro tabulky Fabric SQL se hodnoty v Silver odvodí z `_loaded_at`; nové zdroje je mají od začátku |
| `_loaded_at` jako `datetime2` nebo text ISO 8601 v UTC | všechny | Jednoznačný čas načtení | Odvozený (v Bronze týmu 09 je nyní text) |
| Append-only, obsah beze změny | všechny | Silver lze kdykoli přepočítat | Existující |
| Plné načtení všech tabulek jedním během se stejným `_run_id`; bez dalšího přístupu ke zdroji | Fabric SQL | Konzistentní vazby; zdroj se znovu dotazovat nesmí | Existující; v Bronze týmu 09 nelze ověřit, protože `_run_id` chybí (jen `_loaded_at`) |
| První plné načtení, dál jen přírůstky podle `UPDATED_AT` nebo `CREATED_AT` (sloupce Azure SQL se ověří po načtení), nejvýše jednou denně; překryv okna 2 až 3 dny | Azure SQL | Pozdě dorážející záznamy; duplicity z překryvu odstraní Silver | Existující; překryv okna je odvozený |
| Zachovat všechny verze změněných řádků | Azure SQL | Verze jsou podklad pro stav v čase a storna | Odvozený |
| Zdrojová časová zóna v metadatech; časy beze změny | Fabric SQL, Azure SQL | Zóna je potřeba pro převod na UTC | Odvozený |
| Typy a částky beze ztrátového převodu; ztráty zdokumentovat | Fabric SQL, Azure SQL | Fabric SQL nelze načíst znovu | Odvozený |
| Technický `_sk` i byznys `_id` klíč beze změny | Fabric SQL | Vazby ve zdroji vedou přes `_sk` | Odvozený |
| Surové odpovědi API jako soubory; stažení nejvýše jednou denně | API a otevřená data | Nelze volat API opakovaně kvůli stejným datům | Existující |
| Datum snímku u denních souborů | GTFS, zastávky PID | Platnost verzí v SCD2 | Odvozený |
| Čas pozorování ze zdroje | Golemio | Deduplikace poloh a odjezdů | Odvozený |
| Evidence časového pásma požadavku | Open-Meteo | Převod na UTC | Odvozený |
| Log všech pokusů o stažení, i neúspěšných | API a denní sběr | Metrika úplnosti sběru | Existující |
| Zachycení změny schématu (schema drift) | Azure SQL, API | Nový sloupec se neztratí | Existující |
| Omezený přístup k tabulkám s osobními údaji | `CESTUJICI`, `PODNET_CESTUJICIHO`, `APP_USER` | Pseudonymizace probíhá až v Silver | Odvozený |
