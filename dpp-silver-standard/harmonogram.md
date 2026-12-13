# Harmonogram úkolů

## Projektové milníky

| Termín | Bronze | Silver | GitHub |
| --- | --- | --- | --- |
| Po 7. 12. 2026 · Milník 4 | Matice ingestu v2. Interní data z Fabric SQL už mají všichni, doplní se Azure SQL a další data, která Silver prokazatelně potřebuje. | **Silver I.** Soubor business otázek se zdroji dat u každé otázky, datový model pro vybranou podmnožinu a definice významu dat v této podmnožině. | **GitHub I.** Repo propojené s DEV workspace. Šablony, `CODEOWNERS`, workflow a dodržené konvence. Bronze notebooky a pipeline v repozitáři. |
| Po 14. 12. 2026 · Milník 5 | Matice ingestu v3 se všemi zdroji, které potřebuje Silver. Ingest dat pro vybranou business oblast. | **Silver II.** Datový model a definice významu dat pro všechny otázky DPP, Silver Table Catalog a návrh pravidel datové kvality pro každou tabulku v modelu. | **GitHub II.** Repo, šablony a pravidla pro Silver. |
| Po 21. 12. 2026 · Kontrolní bod bez lekce | Bronze dokončený podle matice ingestu v3. Druhé stažení Azure SQL. | **Silver III.** Implementace Silver pro vybranou business oblast. Typy, deduplikace, klíče, číselníky, časy v UTC, pseudonymizace a karanténa. | **GitHub III.** Veškerý kód pro Bronze v `main`. |

## Postup Silver guildy

| Datum | Stav a výstup |
| --- | --- |
| Út 1. 12. 2026 | Hotovo. Guilda připravila okruh business otázek se zdroji, rozdělila otázky do tří domén a předala squadům zadání s výchozími definicemi pojmů. [#8](https://github.com/leonidfilippov/dpp-silver-standard/issues/8), [#9](https://github.com/leonidfilippov/dpp-silver-standard/issues/9) |
| So 5. 12. 2026 | Převzít jednotlivé výstupy od všech čtyř squadů. [#7](https://github.com/leonidfilippov/dpp-silver-standard/issues/7) |
| Po 7. 12. 2026 · Milník 4 | Zkontrolovat business definice a návrhy datových modelů pro vybranou podmnožinu otázek. Dokončit přípravu prezentace. [#2](https://github.com/leonidfilippov/dpp-silver-standard/issues/2), [#12](https://github.com/leonidfilippov/dpp-silver-standard/issues/12), [#6](https://github.com/leonidfilippov/dpp-silver-standard/issues/6) |
| Út 8. 12. 2026 | Odprezentovat Silver I, připomínky a otevřené otázky. Prezentace trvá 10–15 minut. [#6](https://github.com/leonidfilippov/dpp-silver-standard/issues/6), [#4](https://github.com/leonidfilippov/dpp-silver-standard/issues/4) |
| Po 14. 12. 2026 · Milník 5 | Sjednotit model pro všechny otázky DPP a doplnit business definice. Vydat Silver Table Catalog s pravidly datové kvality pro každou tabulku a aktualizovat standard Silver V2. Potvrdit úplné vstupy pro matici ingestu v3. [#10](https://github.com/leonidfilippov/dpp-silver-standard/issues/10), [#13](https://github.com/leonidfilippov/dpp-silver-standard/issues/13), [#1](https://github.com/leonidfilippov/dpp-silver-standard/issues/1), [#5](https://github.com/leonidfilippov/dpp-silver-standard/issues/5), [#3](https://github.com/leonidfilippov/dpp-silver-standard/issues/3) |
| Po 21. 12. 2026 · Kontrolní bod | Implementovat Silver pro vybranou business oblast. [#11](https://github.com/leonidfilippov/dpp-silver-standard/issues/11) |

## Termíny squadů a návaznosti

| Termín | Co má být hotovo | Odpovědnost |
| --- | --- | --- |
| 6. 12. 2026 | Ověřit vazby, částky a stavy nad Bronze, zapsat mapování definic do README, nahlásit nedostatky dat a připomínky ke standardům. | Squady |
| 7. 12. 2026 | První stažení GTFS. | Squady |
| 14.–20. 12. 2026 | Druhé stažení GTFS. | Squady |
| Průběžně | Denní načítání počasí a přírůstkové zpracování počasí a centrálního Golemia v dohodnutém rozsahu. | Squady |
| 11. 1. 2027, 23:59 | Finální odevzdání datové platformy a dokumentace. | Squady |
| 12. 1. 2027 | Obhajoba projektu. | Squady |
