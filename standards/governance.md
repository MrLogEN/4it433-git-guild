# Governance

## 1. Klasifikace sloupců

### Třídy

| Třída | Význam | Příklady sloupců | Přechod do Silver |
| --- | --- | --- | --- |
| `personal` | Identifikuje osobu přímo nebo nepřímo, včetně stálého ID osoby a volného textu. | `person_full_name`, `person_address`, `document_id`, `person_birthdate` | Podle podtypu: `hash`, `generalize`, `derive` nebo `drop` |
| `internal` | Neosobní provozní a technické údaje a hrubé údaje, které osobu samy neurčují (země, typ dokladu). | `created_at`, `_source`, `_ingested_at`, `_run_id`, `person_registration`, `document_type`, stavy, částky | `keep` |
| `public` | Data z veřejných zdrojů. | GTFS, počasí, svátky, ČSÚ | `keep`, v README musí být licence zdroje |

### Podtypy (pouze u `personal`)

Rozhodující otázka: **„Poznám podle tohoto jednoho údaje, o koho jde?“**

Ano = `direct_identifier`.

Ne, ale v kombinaci s dalšími údaji ano = `quasi_identifier`.

| Podtyp | Význam | Příklady sloupců | Typické metody |
| --- | --- | --- | --- |
| `direct_identifier` | Sám o sobě určí konkrétní osobu. | `person_full_name`, `person_address`, `document_id`, `person_sk` | `hash` (pokud se používá ke spojování), `generalize`, jinak `drop` |
| `quasi_identifier` | Sám nikoho neurčí, ale v kombinaci s jinými údaji ano. | `person_birthdate` (RRRR-MM-DD) | `generalize` nebo `derive`, jinak `drop` |

### Metody pro přechod Bronze → Silver

| `method` | Co se stane | Další pole v YAML |
| --- | --- | --- |
| `keep` | Přenese se beze změny. | – |
| `hash` | Nahradí se pseudonymem (HMAC-SHA256, tajný klíč v Key Vaultu, normalizace před hashováním). | `target`: název nového sloupce, složený z `domain` + `_key`<br>`domain`: druh údaje, např. `passenger` → `passenger_key` |
| `generalize` | Zobecní se na hrubší údaj (datum narození → rok, adresa → městská část). | `target` |
| `derive` | Vypočítá se nový údaj a původní se nepřenáší (volný text → příznak zmínky o zpoždění). | `target` |
| `drop` | Nepřenáší se. | – |

Pole `domain` se uvádí jen u metody `hash`. Je to štítek identity (např. `passenger`, `document`), který se přimíchává při hashování, aby pseudonymy různých identit nebyly zaměnitelné.

### Pravidla

1. Každý sloupec má právě jednu třídu klasifikace a jednu metodu pro přechod mezi Bronze a Silver.
2. Při nejistotě sloupec klasifikovat jako `personal` (citlivý přístup).
3. Při nejistotě u metody zvolit `drop` (sloupec se nepřenese), dokud se neověří, zda je ve Silver potřeba.
4. Sloupec bez klasifikace nebo bez metody se do Silver nepřenese a běh Silver pro danou tabulku skončí chybou, dokud mu nebudou metoda a třída přiřazeny.
5. U `personal` musí být uveden podtyp `direct_identifier` / `quasi_identifier`. U `internal` a `public` podtyp není.
6. U `personal` nesmí být metoda `keep`. Volný text se nepřenáší (`drop`), případně se z něj odvodí údaj (`derive`).
7. Pseudonymizované (`*_key`) i zobecněné sloupce zůstávají v Silver `personal`, protože pseudonymizovaná ani zobecněná data nejsou plně anonymní. Analytik je vidí jen v této upravené podobě, ne jako původní hodnotu. Každý sloupec Silver má třídu, která jde do datového slovníku.
8. Klasifikace tabulek je v YAML souborech v repozitáři (každá tabulka, svůj soubor). Změna se dělá přes Pull Request.

---

## 2. Přístupy, tajemství a logy

### Role a odpovědnost

Role určuje, kdo se o co stará, ne rozsah přístupu. Jeden člen může mít více rolí.

| Role | Odpovídá za |
| --- | --- |
| Tech lead / architekt | architektura, konvence, code review |
| Ingest engineer – interní | Fabric SQL a Azure SQL → bronze |
| Ingest engineer – externí | API a otevřená data → bronze |
| Silver engineer | čištění, pseudonymizace, propojení entit |
| DataOps a governance | DQ, monitoring, přístupy, klasifikace, tajemství |
| Analytik DPP | spotřebitel dat, není člen týmu |

### Kdo vidí co

| | Bronze | Karanténa (obsahuje hodnoty z Bronze) | Silver | DQ report, log běhů | Tajemství |
| --- | --- | --- | --- | --- | --- |
| Člen týmu | čtení, zápis | čtení, zápis | čtení, zápis | čtení, zápis | použití; správa DataOps |
| Analytik DPP | ✗ | ✗ | čtení | čtení | ✗ |

Všichni členové mají stejná práva (malý tým, výuka, Admin v DEV). Zásadní hranice je mezi týmem a analytikem. Tento rozdíl oproti standardu guildy Silver, který odděluje práva rolí podrobněji, je uveden v README v sekci Odchylky od standardu.

1. Analytik není člen workspace a čte jen Silver přes SQL analytics endpoint, bez OneLake souborů.
2. Bronze a karanténa jsou mu skryté. Zákaz se nastavuje přímo na těchto tabulkách (OneLake security, případně `DENY SELECT` na SQL analytics endpointu).
3. Tým určí člena v roli DataOps a governance.
4. Matice se ověří testem pod účtem analytika, výsledek se uloží do repozitáře.

### Tajemství

| Tajemství | Kde | Hodnotu zná |
| --- | --- | --- |
| HMAC klíč | Key Vault | DataOps / Governance |
| Golemio token | Key Vault | DataOps / Governance |
| Fabric / Azure SQL | Fabric connection, školní účet | nikdo (bez hesla) |
| GitHub token | u člena | jen člen |

5. Tajemství nikdy v kódu, parametrech, dokumentaci ani Gitu.
6. Klíč se čte z Key Vaultu za běhu. Jeden HMAC klíč na tým (≥ 256 bitů), nesdílí se. Různé identity (`passenger`, `document`, `email`) se od sebe oddělují polem `domain`.
7. Při podezření na únik výměna klíče a přepočet Silver. Bez Key Vaultu žádná náhrada v notebooku.

### Logy

8. Logy, DQ výsledky a výstupy buněk obsahují jen kódy, počty a technické klíče. Nikdy tajemství ani osobní hodnoty.

---

## 3. Silver – governance pravidla

Doplňují pravidla klasifikace sloupců a technická pravidla T7 a standard guildy Silver. Týkají se ochrany osobních údajů při zpracování Silver. Silver je pseudonymizovaný, ne anonymní.

### Pravidla

1. **Kontroly kvality před ochranou.** Kontroly kvality dat (např. platnost data narození) se dělají nad původními hodnotami z Bronze, dřív než se sloupec zahashuje nebo zobecní. Potom už původní hodnota k dispozici není.
2. **Klíč pro hashování.** Tajný klíč je uložen v Azure Key Vault, nikdy v kódu, parametrech ani Gitu. Spravuje ho DataOps / Governance. Data engineer ani analytik hodnotu klíče nevidí, notebook ho čte za běhu pod identitou pipeline nebo workspace.
3. **Oddělené identity.** Pseudonymy různých identit (`passenger`, `document`, `email`, `phone`) se počítají odděleně podle `domain`. Chybí-li vstupní hodnota, pseudonym je `NULL` a vznikne Data Quality varování `key_incomplete`.
4. **Výměna klíče.** V běžném provozu se klíč nemění, protože by se změnily všechny pseudonymy. Při podezření na únik se vymění a celé Silver se přepočítá z Bronze.
5. **Párování identit.** Probíhá po kontrolách kvality a před ochranou, nad původními hodnotami z Bronze. Hledá tutéž osobu napříč zdroji. Do mapovacích tabulek se ukládají jen klíče, metoda shody a její stav, nikdy původní hodnoty.
6. **Karanténa.** Tabulka karantény obsahuje vadné řádky včetně původních hodnot z Bronze, proto má stejný přístup jako Bronze. Analytik k ní nesmí mít přístup, ani když čte vrstvu Silver.
7. **Logy a metriky.** Tabulky s pravidly a výsledky kontrol kvality dat (DQ), sloupce s příznaky chyb a logy běhů obsahují jen kódy pravidel, počty a technické klíče, nikdy hodnoty osobních sloupců.
8. **Historizace změn (SCD2).** Změna řádku se pozná z hashe řádku spočítaného až po ochraně, jen nad sloupci, které ve Silver zůstaly. Historie tak nepotřebuje původní osobní údaje.
9. **Popis.** Každá tabulka Silver má v OneLake catalogu popis a vlastníka. Třída každého sloupce v datovém slovníku se generuje z YAML.
```[cite: 6]
