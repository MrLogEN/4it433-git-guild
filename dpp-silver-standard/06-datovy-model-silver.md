# Datový model Silver

Společný model ve 3NF pro Silver II. Katalog přebírá návrhy tří domén a sjednocuje jejich vazby. Zápisy tabulek a klíčů v tomto dokumentu označují logické objekty modelu. Konkrétní podobu implementace určí navazující standard Silver.

Model vychází z [doménových návrhů a business definic z Milníku 3](Výstupy%20analýzy/Milnik3), [business otázek](05-business-otazky-final.md), [fyzického schématu Fabric SQL](Podklady%20a%20materialy/source_database_schema.md) a [kontroly výstupů squadů](Otevřené%20body%20z%20výstupů%20-%20milník3.md).

## 1. Společný ER diagram


```mermaid
erDiagram
    CESTUJICI o|--o{ KONTROLA : identita
    REVIZOR o|--o{ KONTROLA : proveruje
    KONTROLA ||--o{ POHLEDAVKA : vznik
    POHLEDAVKA ||--o{ PLATBA : uhrada
    POHLEDAVKA ||--o{ KROK_VYMAHANI : vymahani
    KONTROLA ||--o{ REKLAMACE : spor
    REKLAMACE ||--o{ VRATKA : vysledek
    PLATBA ||--o{ VRATKA : puvodni_uhrada
    CESTUJICI o|--o{ MAPA_IDENTITY : shoda
    UCET ||--|| MAPA_IDENTITY : vyhodnoceni
    UCET ||--o{ VERZE_PROFILU : historie
    UCET o|--o{ RELACE : aktivita
    RELACE ||--o{ UDALOST : obsahuje
    PRODEJ o|--o{ UDALOST : odkaz
    PRODEJ ||--o{ STAV_PRODEJE : pozorovani
    LINKA o|--o{ KONTROLA : lokace
    LINKA o|--o{ PRODEJ : lokace
    UZEL_PID o|--o{ KONTROLA : pres_mapu
    UZEL_PID o|--o{ PRODEJ : pres_mapu
    UZEL_PID o|--o{ PODNET : pres_mapu
```

## 2. Detailní jednotný relační model

Detailní schéma rozepisuje klíče a mapovací tabulky potřebné k propojení tří domén. **PK** označuje klíč řádku, více značek PK v jednom objektu tvoří složený klíč. **FK** označuje logickou vazbu, kterou lze vyhodnotit i při transformaci nebo v pohledu. Plná čára v detailním schématu označuje vazbu, jejíž FK je součástí PK potomka. Zbývající atributy a zdroje popisují katalog a doménové podklady.

```mermaid
---
config:
  theme: base
  htmlLabels: false
  themeVariables:
    primaryColor: "#163D33"
    primaryTextColor: "#F7FEFB"
    primaryBorderColor: "#607D75"
    nodeTextColor: "#F7FEFB"
    textColor: "#F7FEFB"
    lineColor: "#607D75"
    tertiaryColor: "#213931"
    edgeLabelBackground: "#213931"
    rowOdd: "#172C26"
    rowEven: "#223B33"
    attributeBackgroundColorOdd: "#172C26"
    attributeBackgroundColorEven: "#223B33"
---
erDiagram
    CESTUJICI["silver.cestujici"] {
        string passenger_key PK
    }
    REVIZOR["silver.revizor"] {
        bigint inspector_sk PK
        date valid_from
        date valid_to
    }
    KONTROLA["silver.prepravni_kontrola"] {
        bigint inspection_case_sk PK
        string passenger_key FK
        bigint inspector_sk FK
        string line_code FK
        string transport_mode FK
        string stop_key_type FK
        string stop_key FK
        string stop_context FK
        timestamp inspected_at
    }
    POHLEDAVKA["silver.pohledavka"] {
        bigint receivable_sk PK
        bigint inspection_case_sk FK
    }
    PLATBA["silver.platba"] {
        bigint payment_sk PK
        bigint receivable_sk FK
        timestamp payment_at
    }
    KROK_VYMAHANI["silver.collection_vymahani"] {
        bigint collection_action_sk PK
        bigint receivable_sk FK
        date action_date
    }
    REKLAMACE["silver.claim_reklamace_pokuty"] {
        bigint claim_sk PK
        bigint inspection_case_sk FK
    }
    VRATKA["silver.refund"] {
        bigint refund_sk PK
        bigint claim_sk FK
        bigint payment_sk FK
    }
    UCET["silver.app_user"] {
        string app_user_key PK
        timestamp registered_at
    }
    MAPA_IDENTITY["silver.map_app_user_to_passenger"] {
        string app_user_key PK, FK
        string passenger_key FK
        string match_method
        string match_status
    }
    VERZE_PROFILU["silver.app_user_hist"] {
        string app_user_key PK, FK
        timestamp _valid_from PK
        timestamp _valid_to
    }
    RELACE["silver.app_session"] {
        string session_id PK
        string app_user_key FK
        string campaign_id FK
        timestamp session_start_at
    }
    UDALOST["silver.app_event"] {
        string event_id PK
        string session_id FK
        string ticket_sale_id FK
        timestamp event_at
    }
    PRODEJ["silver.ticket_sale"] {
        string ticket_sale_id PK
        string line_code FK
        string transport_mode FK
        string stop_key_type FK
        string stop_key FK
        string stop_context FK
        timestamp sale_at
        int validity_minutes
    }
    STAV_PRODEJE["silver.ticket_sale_status_observation"] {
        string ticket_sale_id PK, FK
        string batch_id PK
        string transaction_status
        timestamp observed_at
    }
    KAMPAN["silver.app_campaign"] {
        string campaign_id PK
    }
    LINKA["silver.ref_line"] {
        string line_code PK
        string transport_mode PK
    }
    MAPA_LINKY_GTFS["silver.map_internal_line_to_gtfs_route"] {
        string line_code PK, FK
        string transport_mode PK, FK
        date snapshot_date PK
        string route_id FK
        timestamp route_valid_from FK
        string match_status
    }
    LINKA_GTFS["silver.gtfs_route_hist"] {
        string route_id PK
        timestamp _valid_from PK
        timestamp _valid_to
    }
    MAPA_ZASTAVKY_PID["silver.map_internal_stop_to_pid_node"] {
        string stop_key_type PK
        string stop_key PK
        string stop_context PK
        string node_id FK
        string match_status
    }
    UZEL_PID["silver.pid_stop_group"] {
        string node_id PK
    }
    NASTUPISTE_PID["silver.pid_stop"] {
        string pid_stop_id PK
        string node_id FK
    }
    VAZBA_PID_GTFS["silver.map_pid_stop_to_gtfs_stop"] {
        string pid_stop_id PK, FK
        string gtfs_stop_id PK, FK
        timestamp stop_valid_from FK
    }
    ZASTAVKA_GTFS["silver.gtfs_stop_hist"] {
        string stop_id PK
        timestamp _valid_from PK
        timestamp _valid_to
    }
    PODNET["silver.podnet_cestujiciho"] {
        bigint submission_sk PK
        string line_code FK
        string transport_mode FK
        string stop_key_type FK
        string stop_key FK
        string stop_context FK
    }

    CESTUJICI o|..o{ KONTROLA : identita
    REVIZOR o|..o{ KONTROLA : proveruje
    KONTROLA ||..o{ POHLEDAVKA : vznik
    POHLEDAVKA ||..o{ PLATBA : uhrada
    POHLEDAVKA ||..o{ KROK_VYMAHANI : vymahani
    KONTROLA ||..o{ REKLAMACE : spor
    REKLAMACE ||..o{ VRATKA : vysledek
    PLATBA ||..o{ VRATKA : puvodni_uhrada
    CESTUJICI o|..o{ MAPA_IDENTITY : shoda
    UCET ||--|| MAPA_IDENTITY : vyhodnoceni
    UCET ||--o{ VERZE_PROFILU : historie
    UCET o|..o{ RELACE : aktivita
    KAMPAN o|..o{ RELACE : zdroj_relace
    RELACE ||..o{ UDALOST : obsahuje
    PRODEJ o|..o{ UDALOST : odkaz
    PRODEJ ||--o{ STAV_PRODEJE : pozorovani
    LINKA o|..o{ KONTROLA : lokace
    LINKA o|..o{ PRODEJ : lokace
    LINKA o|..o{ PODNET : lokace
    LINKA ||--o{ MAPA_LINKY_GTFS : preklad
    LINKA_GTFS o|..o{ MAPA_LINKY_GTFS : vybrana_verze
    MAPA_ZASTAVKY_PID o|..o{ KONTROLA : vstup_lokace
    MAPA_ZASTAVKY_PID o|..o{ PRODEJ : vstup_lokace
    MAPA_ZASTAVKY_PID o|..o{ PODNET : vstup_lokace
    UZEL_PID o|..o{ MAPA_ZASTAVKY_PID : potvrzeny_uzel
    UZEL_PID ||..o{ NASTUPISTE_PID : obsahuje
    NASTUPISTE_PID ||--o{ VAZBA_PID_GTFS : preklad
    ZASTAVKA_GTFS o|..o{ VAZBA_PID_GTFS : vybrana_verze
```

| Propojení | Podmínka spojení |
| --- | --- |
| Kontrola ↔ aplikace a prodej | `passenger_key` → potvrzená mapa účtů → `app_user_key` v relaci → `session_id` v události → `ticket_sale_id`. Kandidáty vyhodnotit na zrnu kontroly. Reklamaci připojit samostatně přes `inspection_case_sk`. |
| Kontrola, prodej a podnět ↔ linka | Spojit celé `(line_code, transport_mode)`. Pro GTFS vybrat mapu k datu referenčního snímku a potvrzenou verzi `(route_id, route_valid_from)`. Začátek platnosti verze může předcházet datu snímku. |
| Kontrola, prodej a podnět ↔ uzel | Spojit celé `(stop_key_type, stop_key, stop_context)`. `stop_context` představuje rozlišující kontext obce nebo linky. Pro jednoznačný vstup bez dalšího kontextu se použije hodnota `bez_upresneni`. Do prostorových výpočtů vstupuje pouze potvrzený `node_id`. |
| Uzel PID ↔ zastávka GTFS | Přechod přes nástupiště PID a jeho dvojice s GTFS ze snímku použitého pro seznam PID. Vazba může vrátit více nástupišť, výsledky na úrovni uzlu se proto agregují po `node_id`. |
| Prodej ↔ počasí, událost ↔ svátek | Časová obohacení z katalogu. Počasí přes UTC hodinu a určený měřicí bod, svátek přes místní datum. |

### Identita cestujícího a účet

- **Cestující.** `passenger_key` je HMAC-SHA256 ze stabilního `CESTUJICI.PERSON_SK`. Stejný vstup poskytuje `PREPRAVNI_KONTROLA.PERSON_ID`, který na `PERSON_SK` odkazuje ve [fyzickém schématu](Podklady%20a%20materialy/source_database_schema.md#deklarované-cizí-klíče). Záznamy osob s různými `PERSON_SK` zůstávají samostatné, dokud není doložena duplicita.
- **Účet.** `app_user_key` je HMAC-SHA256 z `APP_USER_ID` shodně pro `APP_USER` a `APP_SESSION`. Účet má stálý klíč a samostatné verze profilu. Prodej z aplikace se účtu přiřazuje přes `APP_EVENT.TICKET_SALE_ID → SESSION_ID → APP_SESSION.APP_USER_ID`. Přiřazení používá přednostně událost `PURCHASE_COMPLETED`. Jinou událost lze využít při jediné doložené shodě účtu. Konflikt účtů se vykáže jako nejednoznačný a prodej se osobě nepřiřadí.
- **Párování.** Nad Bronze se zkusí shoda `PERSON_CRM_ID`. Pokud CRM ID účtu chybí, použije se úplná a jednoznačná shoda normalizovaného jména, příjmení a data narození. Jména se sjednotí ve velikosti písmen, diakritice a mezerách, zástupná data narození se vynechají. Mapa má jeden výsledek na účet a obsahuje klíče, metodu a stav `matched`, `ambiguous` nebo `unmatched`. Pouze `matched` má vyplněný `passenger_key`. Více účtů jedné osoby je platná vazba. Profilace doložila 10 746 shod přes CRM ID, ale v tehdejším snímku mělo účet jen 397 ze 4 220 kontrolovaných osob. Pokrytí se přepočítá z použitých dávek.
- **Reprodukovatelnost HMAC.** Všechny transformace v jednom squadu používají stejný stabilní tajný klíč. Vstupem je UTF-8 bez BOM z `json.dumps(["v1", domain, value], ensure_ascii=False, separators=(",", ":"))`, například `["v1","passenger","12345"]`. Druhá doména je `app_user`. `PERSON_SK` se serializuje jako desetinné celé číslo bez úvodních nul. Textové `APP_USER_ID` se v obou tabulkách zpracuje shodně, s ořezem pomocí Python `str.strip()` a zachováním velikosti písmen. Před nasazením se ověří, že normalizace neslučuje různé účty. Výstup je 64 malých hexadecimálních znaků. Chybějící nebo neplatný vstup znamená chybějící klíč a DQ nález. Při změně klíče či formátu se společně přepočítají entity i vazby z Bronze.

### Lokace a čas

- **Linka.** Společný klíč tvoří normalizované číslo linky a druh dopravy. Číselné linky se sjednotí odstraněním úvodních nul. Chybějící druh lze doplnit z reference pouze při jednoznačné shodě. Překlad na GTFS používá číslo linky a druh dopravy. `route_id` zůstává identifikátorem GTFS. Linka 119 byla v profilovaném snímku bez shody v GTFS.
- **Zastávka.** Kontroly vstupují do mapy přes `STATION_STOP_NAME`, prodeje a podněty přes interní `STOP_ID`. Pro kód lze použít název `STOP_REPORTED` z podnětu se stavem `EXACT_MATCH`. Výstupem je `node_id` uzlu PID. Více shod může rozlišit doložený kontext obce nebo linky. Profilace doložila název pro 109 ze 130 kódů, přiřazení uzlu čeká na ověření. Prodeje bez lokace mají vlastní skupinu pro výsledky na úrovni sítě.
- **Historizace.** GTFS a profil účtu používají nepřekrývající se intervaly `[_valid_from, _valid_to)`. Časová vazba spojí klíč entity s jedinou verzí, která začala nejpozději při události a končí až po ní nebo je stále otevřená (`_valid_to IS NULL`). Mapování GTFS vychází ze stejného snímku jako cílové entity. Druhý úplný snímek umožní uzavřít zaniklé verze i vazby a ověřit stabilitu klíčů. Pro události před prvním snímkem se případné přiřazení první verze označí jako aproximace. Změny profilu účtu jsou doložené od pozorování ve snímku. Seznam PID je jeden doložený snímek. Historie Fabric SQL vychází z datovaných událostí a stavů k datu snímku.
- **Časy.** Okamžiky se srovnávají v UTC, lhůty a denní souhrny podle pražského kalendáře. Původní čas zůstává dohledatelný. Při neověřené zóně Azure SQL se hodinové a mezisystémové výsledky označí jako neověřené. Počasí se připojí přes UTC hodinu a určený měřicí bod. Svátky přes místní datum.

## 3. Silver Table Catalog

**Zdroj pojmenování.** Pro návrh V2 používáme názvy v `snake_case`, schéma `silver` pro datové tabulky, `meta` pro technické tabulky a tvar `silver.quarantine_<tabulka>` pro karanténu. U tabulek převzatých ze zdroje zachováváme název entity malými písmeny. Číselníky mají prefix `ref_`, mapovací tabulky tvar `map_<zdroj>_to_<cíl>` a tabulky SCD2 příponu `_hist`. [Konvence pojmenování Git guildy](https://github.com/MrLogEN/4it433-git-guild/blob/main/standards/pojmenovani_tabulek.md#tabulky) · [Návrh standardu Silver V2, § 2](01-definice-standardu.md#2-pojmenování)

**Jak číst sloupec Rozsah**

- **C (core)** — tabulka potřebná pro některou ze základních otázek 1, 5, 6, 8 a 11 nebo pro společné kontroly kvality dat.
- **O (optional)** — tabulka pro volitelnou otázku nebo doplňující pohled na základní data.
- **H (SCD2)** — doplňkový příznak k **C** nebo **O**. Verze má interval `[_valid_from, _valid_to)`. Při změně se uzavře předchozí verze a vznikne nová s `_valid_to IS NULL`. [Pravidla historizace V2](01-definice-standardu.md#6-historizace)

Například `silver.prepravni_kontrola` má **C**, `silver.gtfs_route_hist` má **C, H** a `silver.app_user_hist` má **O, H**.

| Název tabulky | Popis | Zrno a klíč | Vstup z Bronze nebo odvození | Vazba nebo specifická kontrola | Rozsah |
| --- | --- | --- | --- | --- | --- |
| `meta.dq_issue` | Nález pravidla na konkrétním záznamu. | Nález · běh + pravidlo + tabulka + klíč a verze řádku | Výstup kontrol DQ | Odkaz na dávku nebo karanténu. Pro Q14 sloučit opakované nálezy na stejném řádku. | O |
| `meta.dq_results` | Souhrn průběhu a výsledků kontrol kvality. | Výsledek · běh + tabulka + pravidlo | Výstup kontrol DQ | Počet vyhodnocených řádků a selhání. | C |
| `meta.dq_rule` | Registr pravidel kvality dat a jejich reakcí. | Pravidlo · rule_id | Konfigurace DQ | Každé pravidlo má jednoznačný kód, podmínku, závažnost, reakci a odpovědnou doménu. | C |
| `silver.app_campaign` | Kampaň nebo notifikace v aplikaci. | Kampaň · campaign_id | APP_CAMPAIGN | Ověřit čas a nezáporný počet odeslání. Rozlišit neodeslané kampaně. | O |
| `silver.app_event` | Událost v mobilní aplikaci. | Událost · event_id | APP_EVENT | Vazba na relaci a případný prodej. Ověřit typ a časovou posloupnost. | C |
| `silver.app_session` | Jedna návštěva uživatele v aplikaci. | Relace · session_id | APP_SESSION | Vazba na účet a případnou kampaň. Označit osiřelé relace a konec před začátkem. | C |
| `silver.app_store_review` | Hodnocení aplikace v obchodě. | Recenze · review_id | APP_STORE_REVIEW | Verze aplikace a obchod. Hodnocení 1–5. | O |
| `silver.app_user` | Pseudonymizovaný účet aplikace. | Pozorovaný účet · app_user_key | APP_USER | Ověřit čas registrace a jeho konzistenci mezi dávkami. | C |
| `silver.app_user_hist` | Pozorované změny profilu účtu. | Verze profilu · app_user_key + _valid_from | Dvě plné dávky APP_USER | Vazba na účet. Ověřit nepřekryv a jedinou aktuální verzi. | O, H |
| `silver.cestujici` | Pseudonymizovaný záznam cestujícího. | Záznam osoby · passenger_key z PERSON_SK | CESTUJICI | Pseudonym je unikátní. Datum narození zobecnit na rok a podezření na duplicitní osobu evidovat v DQ. | C |
| `silver.claim_reklamace_pokuty` | Reklamace přirážky a její výsledek. | Reklamace · claim_sk, business ID claim_id | CLAIM_REKLAMACE_POKUTY | Vazba na kontrolu. Ověřit soulad stavu, výsledku a času vyřízení. | C |
| `silver.collection_vymahani` | Datovaný krok vymáhání pohledávky. | Krok · collection_action_sk, business ID collection_action_id | COLLECTION_VYMAHANI | Vazba na pohledávku. Ověřit pořadí a kombinaci typu kroku a stavu. | C |
| `silver.csu_obyvatelstvo` | Roční počet obyvatel městské části. | Roční údaj · city_district_code + rok | ČSÚ obyvatelstvo | Vazba na městskou část. Použít jeden součet nebo úplné nepřekrývající se skupiny. | O |
| `silver.csu_ubytovani_turismus` | Statistika hostů a přenocování podle území a rezidence. | Údaj · ukazatel + období + území + rezidence | ČSÚ ubytování | Ověřit časové zrno a rozlišení součtu od rezidentů a nerezidentů. | O |
| `silver.gtfs_agency_hist` | Verze organizátora dopravy z GTFS. | Verze organizátora · agency_id + _valid_from | GTFS agency | Kontrolovat nepřekryv a platnost vůči příslušnému snímku. | O, H |
| `silver.gtfs_route_hist` | Verze linky podle snímků jízdních řádů. | Verze linky · route_id + _valid_from | GTFS routes | Vazba na organizátora. Kontrolovat hranice platnosti a nepřekryv verzí. | C, H |
| `silver.gtfs_route_sub_agency_hist` | Časová vazba GTFS linky na skutečného dopravce. | Verze dvojice · route_id + sub_agency_id + _valid_from | GTFS route_sub_agencies | Vazba M:N. Ověřit oba konce ve stejném snímku. | O, H |
| `silver.gtfs_stop_hist` | Verze zastávky nebo nástupiště GTFS. | Verze zastávky · stop_id + _valid_from | GTFS stops | Kontrolovat souřadnice a nepřekryv verzí. | C, H |
| `silver.gtfs_sub_agency_hist` | Verze skutečného dopravce z rozšíření GTFS. | Verze dopravce · sub_agency_id + _valid_from | GTFS route_sub_agencies | Ověřit jednoznačnost identifikátoru dopravce ve snímku. | O, H |
| `silver.map_app_user_to_passenger` | Výsledek párování účtu aplikace s cestujícím. | Vyhodnocený účet · app_user_key | APP_USER, CESTUJICI | Vazba na účet a potvrzenou osobu. Evidovat nepárované i nejednoznačné účty. | C |
| `silver.map_internal_line_to_gtfs_route` | Přiřazení referenční linky k verzi linky GTFS. | Výsledek ve snímku · line_code + transport_mode + snapshot_date | Interní linky, GTFS routes | Nejvýše jedna potvrzená verze GTFS ve snímku. | C |
| `silver.map_internal_stop_to_pid_node` | Přiřazení interního identifikátoru zastávky k uzlu PID. | Vyhodnocený vstup · stop_key_type + stop_key + stop_context | PREPRAVNI_KONTROLA, TICKET_SALE, PODNET_CESTUJICIHO, seznam PID | Do prostorové agregace vstupuje pouze potvrzený node_id. | C |
| `silver.map_pid_stop_group_to_city_district` | Přiřazení uzlu PID k městské části. | Vyhodnocený uzel · node_id | Seznam PID, hranice MČ (GeoJSON) | Bod v polygonu. Hranici nebo více kandidátů označit jako nejednoznačné. | O |
| `silver.map_pid_stop_to_gtfs_stop` | Vazba nástupiště PID na zastávku GTFS v referenčním snímku. | Dvojice · pid_stop_id + gtfs_stop_id | Seznam zastávek PID, GTFS stops | Ověřit obě strany vůči referenčnímu snímku. | C |
| `silver.openmeteo_weather` | Hodinové pozorování počasí pro určený bod. | Hodina v bodě · weather_at + latitude + longitude | Open-Meteo | Ověřit zónu požadavku, duplicity a mezery hodin. | O |
| `silver.pid_stop` | Nástupiště ze seznamu PID. | Nástupiště · pid_stop_id | Seznam zastávek PID | Nástupiště patří uzlu. Ověřit souřadnice a unikátnost klíče. | C |
| `silver.pid_stop_group` | Uzel sdružující nástupiště PID. | Uzel · node_id | Seznam zastávek PID | Referenční úroveň pro prostorové spojení kontrol a prodejů. | C |
| `silver.pid_stop_line` | Vazba nástupiště na obsluhující linku. | Dvojice · pid_stop_id + line_code + transport_mode | Seznam zastávek PID | Více linek na nástupiště je přípustných. Použít úplný klíč linky. | O |
| `silver.pid_stop_zone` | Vazba nástupiště na tarifní pásmo. | Dvojice · pid_stop_id + zone_code | Seznam zastávek PID | Více pásem na nástupiště je přípustných. | O |
| `silver.platba` | Úhrada pohledávky nebo pokus o úhradu. | Pokus · payment_sk, business ID payment_id | PLATBA | Vazba na pohledávku. Ověřit stav, částku a čas platby na místě proti kontrole. | C |
| `silver.podnet_cestujiciho` | Podnět cestujícího včetně tématu a vyřízení. | Podnět · submission_sk, business ID submission_id | PODNET_CESTUJICIHO | Vazba na linku, uzel a téma. Rozlišit čas incidentu, podání a vyřízení. | O |
| `silver.pohledavka` | Předepsaná přirážka a stav dluhu. | Pohledávka · receivable_sk, business ID receivable_id | POHLEDAVKA | Vazba na kontrolu. Ověřit splatnost a zůstatek s ohledem na rozhodnuté reklamace. | C |
| `silver.prepravni_kontrola` | Případ přepravní kontroly. | Případ · inspection_case_sk, business ID case_id | PREPRAVNI_KONTROLA | Vazba na cestujícího, revizora, linku a mapu uzlu. Ověřit složení data a času. | C |
| `silver.quarantine_<tabulka>` | Vyřazené řádky jedné cílové tabulky ve schématu `silver`. Příklad `silver.quarantine_platba` pro `silver.platba`. | Vyřazený řádek a jeho verze × běh | Vyřazené vstupní záznamy | Zachovat odkaz na zdroj a důvody pro opakované zpracování. Přístup omezit po tabulkách podle [standardu V2, § 5](01-definice-standardu.md#5-kvalita-dat-a-karanténa). | C |
| `silver.ref_app_event_type` | Číselník typů událostí aplikace. | Hodnota · code | APP_EVENT | Rozlišit nákup, aktivaci a ostatní události. | C |
| `silver.ref_campaign_target` | Číselník cílových skupin kampaní. | Hodnota · code | APP_CAMPAIGN | Sjednotit význam cílení kampaně. | O |
| `silver.ref_campaign_type` | Číselník druhů kampaní a oznámení. | Hodnota · code | APP_CAMPAIGN | Rozlišit kampaně s odesíláním a ostatní. | O |
| `silver.ref_city_district` | Referenční seznam městských částí Prahy. | Městská část · district_code | Hranice MČ (GeoJSON) | Ověřit unikátnost kódů a platnost geometrie. | O |
| `silver.ref_claim_reason` | Číselník důvodů podání reklamace. | Hodnota · code | CLAIM_REKLAMACE_POKUTY.CLAIM_REASON | Ověřit jednoznačný převod důvodu. | C |
| `silver.ref_claim_resolution` | Číselník výsledků reklamace. | Hodnota · code | CLAIM_REKLAMACE_POKUTY.RESOLUTION | Rozlišit plné uznání, částečné uznání a ostatní výsledky. | C |
| `silver.ref_claim_status` | Číselník stavů reklamace. | Hodnota · code | CLAIM_REKLAMACE_POKUTY.CLAIM_STATUS | Rozlišit probíhající a ukončené reklamace. | C |
| `silver.ref_collection_action_status` | Číselník stavů jednotlivých kroků vymáhání. | Hodnota · code | COLLECTION_VYMAHANI.STATUS | Konečnost vyhodnocovat v kombinaci s typem kroku po potvrzení významu. | C |
| `silver.ref_collection_action_type` | Číselník kroků vymáhání. | Hodnota · code | COLLECTION_VYMAHANI.ACTION_TYPE | Uchovat pořadí kroků. | C |
| `silver.ref_country` | Číselník zemí registrace cestujících. | Hodnota · code | CESTUJICI.PERSON_REGISTRATION | Označit neznámé nebo nestandardní hodnoty. | O |
| `silver.ref_csu_indicator` | Číselník statistických ukazatelů a jejich jednotek. | Ukazatel · code | ČSÚ ubytování | Ověřit, že kód jednoznačně určuje význam a jednotku. | O |
| `silver.ref_holiday` | Referenční kalendář českých státních svátků. | Svátek · holiday_date | Nager.Date | Ověřit pokrytí všech analyzovaných let. | O |
| `silver.ref_line` | Referenční seznam interních a síťových linek. | Linka · line_code + transport_mode | Interní lokace, GTFS, seznam PID | Ověřit kolize normalizovaných kódů ve stejném druhu dopravy. | C |
| `silver.ref_os` | Číselník operačních systémů v aplikaci. | Hodnota · code | APP_SESSION, APP_USER | Sjednotit zdrojové hodnoty systémů. | O |
| `silver.ref_passenger_category` | Číselník tarifních kategorií cestujících. | Hodnota · code | TICKET_SALE | Ověřit známou tarifní kategorii. | O |
| `silver.ref_payment_channel` | Číselník kanálů úhrady pohledávky. | Hodnota · code | PLATBA.PAYMENT_CHANNEL | Ověřit jednoznačné mapování kanálu. | C |
| `silver.ref_payment_method` | Sdílený číselník způsobů úhrady pohledávek a jízdenek. | Hodnota · code | PLATBA, TICKET_SALE | Sjednotit hodnoty z obou zdrojů. | C |
| `silver.ref_payment_status` | Číselník stavů pokusů o úhradu pohledávky. | Hodnota · code | PLATBA.PAYMENT_STATUS | Rozlišit úspěšné a neúspěšné úhrady. | C |
| `silver.ref_receivable_status` | Číselník stavů pohledávky. | Hodnota · code | POHLEDAVKA.STATUS | Rozlišit otevřené, uhrazené a zrušené pohledávky. | C |
| `silver.ref_refund_status` | Číselník stavů pokusů o vrácení peněz. | Hodnota · code | REFUND | Rozlišit dokončenou a selhanou vratku. | C |
| `silver.ref_resolution_type` | Číselník způsobů vyřízení podnětu. | Hodnota · code | PODNET_CESTUJICIHO.RESOLUTION_TYPE | Ověřit přípustný způsob vyřízení. | O |
| `silver.ref_sale_status` | Číselník stavů prodeje jízdenky. | Hodnota · code | TICKET_SALE.TRANSACTION_STATUS | Rozlišit úspěšný prodej, storno a vrácení. | C |
| `silver.ref_sales_channel` | Číselník prodejních kanálů jízdenek. | Hodnota · code | TICKET_SALE | Rozlišit aplikaci, automat, terminál a další kanály. | C |
| `silver.ref_stop_match_status` | Číselník stavů přiřazení zastávky u podnětu. | Hodnota · code | PODNET_CESTUJICIHO.STOP_MATCH_STATUS | Pro mapování z podnětů použít jen doložené přesné shody. | O |
| `silver.ref_store` | Číselník obchodů s aplikacemi. | Hodnota · code | APP_STORE_REVIEW | Ověřit případnou vazbu obchodu na operační systém. | O |
| `silver.ref_submission_category` | Číselník hlavních témat podnětů. | Hodnota · code | PODNET_CESTUJICIHO.CATEGORY | Ověřit přípustnou kategorii. | O |
| `silver.ref_submission_channel` | Číselník kanálů podání podnětu. | Hodnota · code | PODNET_CESTUJICIHO.SUBMISSION_CHANNEL | Ověřit přípustný kanál. | O |
| `silver.ref_submission_status` | Číselník stavů vyřízení podnětu. | Hodnota · code | PODNET_CESTUJICIHO.STATUS | Rozlišit otevřené a uzavřené případy. | O |
| `silver.ref_submission_subcategory` | Číselník podrobných témat podnětů. | Hodnota · code | PODNET_CESTUJICIHO.SUBCATEGORY | Ověřit příslušnost podkategorie ke kategorii. | O |
| `silver.ref_submission_type` | Číselník typů podnětů. | Hodnota · code | PODNET_CESTUJICIHO.SUBMISSION_TYPE | Rozlišit stížnost, návrh a ostatní typy. | O |
| `silver.ref_tariff_zone` | Číselník tarifních pásem PID. | Hodnota · code | Seznam zastávek PID | Ověřit přípustné kódy pásem. | O |
| `silver.ref_ticket_type` | Číselník typů jízdenky a doložených vlastností typu. | Hodnota · code | TICKET_SALE | Délku platnosti převzít z typu pouze při doložené závislosti. | C |
| `silver.ref_transport_mode` | Sdílený číselník druhů dopravy. | Hodnota · code | PREPRAVNI_KONTROLA, PODNET_CESTUJICIHO, GTFS routes | Sjednotit interní názvy a kódy GTFS. | C |
| `silver.ref_weather_code` | Číselník kódů meteorologických podmínek. | Hodnota · code | Open-Meteo | Ověřit přípustný kód WMO. | O |
| `silver.refund` | Pokus o vrácení peněz po reklamaci. | Pokus · refund_sk, business ID refund_id | REFUND | Vazba na reklamaci a původní platbu. Ověřit shodný případ. | C |
| `silver.revizor` | Revizor s doloženým obdobím oprávnění. | Revizor · inspector_sk | REVIZOR | Převzít období ze zdroje, ověřit hranice a kontroly mimo platnost. | O |
| `silver.ticket_sale` | Deduplikovaný prodej jízdenky. | Prodej · ticket_sale_id | TICKET_SALE | Typ, kanál, způsob platby a doložená platnost z VALIDITY_MINUTES. Lokace přes mapy a účet přes relaci a událost. | C |
| `silver.ticket_sale_status_observation` | Pozorovaný stav prodeje v konkrétní dávce. | Pozorování · ticket_sale_id + batch_id | Verze TICKET_SALE | Jeden deterministicky vybraný stav za dávku. Uchovat čas pozorování a UPDATED_AT. | C |

Prodej zůstává jeden na `TICKET_SALE_ID` i při opětovném zaslání s novým technickým ID. Změny řadíme podle `UPDATED_AT` a času ingestu. Při shodě použijeme dokumentované pořadí stavů a hash obsahu a zaznamenáme konflikt. Pro dobu zápisu se samostatně uchová **první pozorované** `CREATED_AT`. Čas pozorování stavu ve snímku i `UPDATED_AT` mají vlastní význam. Datum storna vyžaduje doloženou událost.

Každá tabulka kontroluje unikátnost klíče a povinné hodnoty. Chybějící klíč nebo nepřevoditelná povinná hodnota vedou ke karanténě. Osiřelý odkaz, neznámý číselník a nejednoznačné mapování dávají varování. Překryv verzí blokuje použití dotčené vazby do opravy. U podezřelé ceny se eviduje DQ nález a zdrojová hodnota. Automatický přepočet vyžaduje doloženou jednotku a jednoznačné pravidlo. Změnu dluhu doloženou uznanou reklamací zohlední pravidlo pro kontrolu zůstatku.

## 4. Business definice

Tabulka vychází z [výstupu Squadu 4](Výstupy%20analýzy/Milnik3/Business_definice.md) a mapuje pojmy na tabulky a sloupce sjednoceného modelu. Čitatel a jmenovatel používají stejnou kohortu a referenční datum. Platby, vratky a kroky vymáhání se před spojením agregují na potřebné zrno. Pracovní volby jsou označené přímo u výpočtu.

| Pojem | Význam | Výpočet | Zdroj |
| --- | --- | --- | --- |
| **Čistý výnos z přirážek** | Částka, která DPP z přirážek skutečně zůstala. | **1.** Za každou pohledávku sečíst platby `SUCCESS`. Osiřelé platby vykázat v DQ. **2.** Samostatně sečíst vratky `COMPLETED` po uznané reklamaci. Vratku přiřadit přes původní platbu a ověřit, že její reklamace patří ke stejnému případu. **3.** Odečíst součet vratek od součtu plateb za pohledávku a výsledek přiřadit měsíci kontroly. **4.** Náklady vymáhání uvést samostatně a ověřit, zda jsou v částce platby zahrnuté. | `silver.platba` (`payment_amount`, `payment_status`, `receivable_sk`, `payment_sk`), `silver.refund` (`refund_amount`, `refund_status`, `payment_sk`, `claim_sk`), `silver.claim_reklamace_pokuty`, `silver.pohledavka` a `silver.prepravni_kontrola` (`inspection_case_sk`, místní datum kontroly). Náklady z `silver.collection_vymahani.additional_cost`. |
| **Výtěžnost** | Podíl předepsaných přirážek, který se podařilo vybrat po odečtení dokončených vratek. | **1.** Vymezit stejnou kohortu pohledávek a období pro čitatel i jmenovatel. Pracovně vykázat zrušené pohledávky mimo oba součty. **2.** Čistý výnos vydělit součtem předepsaných částek `surcharge_due`. Při nulovém jmenovateli vrátit `NULL`. **3.** Pro finální metodiku potvrdit, zda jmenovatel upravit o snížení po uznané reklamaci. | Výpočet čistého výnosu, `silver.pohledavka` (`receivable_sk`, `surcharge_due`, `surcharge_original`, `status`) a `silver.claim_reklamace_pokuty.surcharge_after` pro posouzení alternativního jmenovatele. |
| **Nevymahatelná pohledávka** | Pohledávka, u které vymáhání doloženě skončilo a zůstal neuhrazený dluh. | **1.** K referenčnímu datu vyhledat doloženou konečnou kombinaci kroku a stavu vymáhání. **2.** Zahrnout pohledávky s kladným zůstatkem mimo zrušené případy. Pro stav k načtení použít `outstanding_amount`. **3.** Otevřenou exekuci vykázat jako probíhající. Pokud konečný stav nelze z dat určit, vykázat pohledávku jako neurčenou. | `silver.collection_vymahani` (`receivable_sk`, `action_type`, `action_date`, `status`) a `silver.pohledavka` (`status`, `outstanding_amount`). |
| **Recidivista** | Identifikovaná osoba s alespoň dvěma případy kontroly bez platné jízdenky v posledních 12 kalendářních měsících. | **1.** K referenčnímu datu vybrat případy z posledních 12 kalendářních měsíců s doloženou totožností (zdrojové `Y`). **2.** Zahrnout uhrazené i neuhrazené případy. Vyřadit doložené zrušení přestupku a zvlášť vykázat kontroly bez doložené totožnosti a částečně uznané reklamace s nejasným dopadem. **3.** Spočítat unikátní případy po `passenger_key`. Jako recidivistu zařadit osobu se dvěma a více takovými případy. U neúplného okna uvést pokryté období. | `silver.prepravni_kontrola` (`inspection_case_sk`, `passenger_key`, místní datum kontroly, `identification_provided`) a `silver.claim_reklamace_pokuty` (`inspection_case_sk`, `claim_status`, `resolution`, `surcharge_after`). |
| **Zvýhodněná úhrada** | Skutečně zaplacená nižší tarifní přirážka na místě nebo ve zvýhodněné lhůtě. | **1.** Ověřit, že `0 < surcharge_due < surcharge_original`. **2.** Sečíst úspěšné úhrady na místě nebo nejpozději v místní den `discount_deadline` včetně. Součet musí dosáhnout zvýhodněné částky. **3.** Přiznanou sazbu bez plné úhrady a snížení částky pouze z titulu reklamace vykázat zvlášť. | `silver.pohledavka` (`surcharge_original`, `surcharge_due`, `discount_deadline`), `silver.platba` (`receivable_sk`, `payment_amount`, `payment_status`, `payment_at`), `silver.prepravni_kontrola.paid_on_site` a `silver.claim_reklamace_pokuty.surcharge_after`. |
| **Doba úhrady** | Počet místních kalendářních dní od kontroly do plné úhrady pohledávky. | **1.** Seřadit platby `SUCCESS` podle času a průběžně sčítat jejich částky. **2.** Vybrat první platbu, kterou kumulované úhrady dosáhly kladné částky splatné v čase té platby. **3.** Od místního data této platby odečíst místní datum kontroly. Potvrzená úhrada na místě má 0 dní a neuhrazené případy mají `NULL`. **4.** Případy uzavřené samotným snížením dluhu po reklamaci vykázat zvlášť. | `silver.prepravni_kontrola` (místní datum kontroly, `paid_on_site`), `silver.platba` (`receivable_sk`, `payment_at`, `payment_amount`, `payment_status`), `silver.pohledavka.surcharge_due` a `silver.claim_reklamace_pokuty` (`resolved_at`, `surcharge_after`). |
| **Úspěšná reklamace** | Vyřízená reklamace uznaná úplně nebo zčásti. | **1.** Vybrat unikátní reklamace s `claim_status = RESOLVED` a výsledkem `ACCEPTED`, `PARTIALLY_ACCEPTED` nebo `REJECTED`. **2.** Pro každý důvod vydělit počet reklamací s výsledkem `ACCEPTED` nebo `PARTIALLY_ACCEPTED` počtem všech vybraných reklamací daného důvodu. **3.** Otevřené, stažené a nerozhodnuté reklamace vykázat zvlášť. | `silver.claim_reklamace_pokuty` (`claim_sk`, `claim_reason`, `claim_status`, `resolution`). |
| **Doba vyřízení reklamace** | Čas od podání do rozhodnutí o reklamaci. | **1.** Vybrat rozhodnuté reklamace. **2.** Vypočítat `resolved_at − submitted_at` v hodinách. Chybějící nebo zápornou délku vykázat v DQ. **3.** Překročení lhůty vyhodnotit po potvrzení použitelné hranice. | `silver.claim_reklamace_pokuty` (`claim_sk`, `claim_status`, `submitted_at`, `resolved_at`). |
| **Aktivní uživatel** | Účet aplikace s alespoň jednou doloženou relací v posledních 30 dnech. | **1.** Stanovit referenční okamžik a 30denní okno, které jím končí. Pro srovnávaná období použít společné časové pokrytí. **2.** Vybrat relace začínající v okně a spočítat unikátní `app_user_key` s alespoň jednou relací. **3.** Relace bez doloženého účtu vykázat v DQ. | `silver.app_session` (`session_id`, `app_user_key`, `session_start_at`) a `silver.app_user` (`app_user_key`). |
| **Zpoždění záznamu** | Doba mezi uskutečněním prodeje a jeho prvním pozorovaným zápisem. | **1.** Deduplikovat prodeje na `ticket_sale_id` a určit první pozorované `CREATED_AT`. **2.** Ověřit zdrojový význam `CREATED_AT` a porovnatelnost časů. Vypočítat `CREATED_AT − sale_at` v minutách. **3.** Záporné, chybějící nebo časově nedoložené hodnoty vykázat v DQ mimo rozdělení zpoždění. | `silver.ticket_sale` (`ticket_sale_id`, `sale_at`, první pozorované `CREATED_AT` z dávek `TICKET_SALE`). |
| **Stabilní hotspot** | Linka nebo uzel, kde se v téže hodině opakovaně koncentrují kontroly s přirážkou vzhledem k počtu prodejů. | **1.** Agregovat případy kontroly s přirážkou a deduplikované úspěšné prodeje na stejné zrno. Po lince × hodině a uzlu × hodině počítat samostatně. **2.** V každé skupině vydělit počet případů kontroly počtem prodejů. Prodeje bez lokace vykázat na úrovni sítě. **3.** Vyřadit skupiny s nulovým či nedoloženým jmenovatelem a uplatnit dohodnutou minimální četnost. **4.** Pracovně označit místo za stabilní hotspot, pokud se v dané hodině dostane do horních 5 % alespoň ve 4 ze 7 celých společných měsíců. | `silver.prepravni_kontrola`, `silver.ticket_sale`, `silver.ticket_sale_status_observation`, `silver.ref_line` a `silver.map_internal_stop_to_pid_node`. |
| **Stav jízdenky z aplikace v okamžiku kontroly** | Jedna kategorie na kontrolu podle jízdenek doložených pro potvrzený účet cestujícího. | **1.** Ověřit účet a časové pokrytí. Při chybějícím ověření účtu nebo neúplném pokrytí uvést **neznámý stav**. **2.** Pro potvrzený účet vybrat doložené prodeje. Pro prošlé a neaktivované jízdenky použít pracovní okno 72 hodin před kontrolou. Pokud nelze rozhodnout dopad storna nebo vratky na stav při kontrole, uvést **neznámý stav**. Poslední stav prodeje dokládá stav pouze v čase jeho pozorování. **3.** Za platnou považovat jízdenku koupenou nejpozději při kontrole, pokud čas kontroly leží v intervalu `[aktivace, aktivace + délka platnosti)`. Použít první doloženou aktivaci a délku platnosti konkrétního prodeje. **4.** Při více kandidátech použít pořadí platná, koupená a dosud neaktivovaná, prošlá a koupená do pěti minut po kontrole. Nákup a aktivaci v těchto pěti minutách evidovat i zvlášť. **5.** Při úplném pokrytí bez kandidáta uvést **bez doložené jízdenky v aplikaci**. | `silver.prepravni_kontrola` (`inspected_at`, `passenger_key`), `silver.map_app_user_to_passenger`, `silver.app_user`, `silver.app_session`, `silver.app_event` (`event_name`, `event_at`, `ticket_sale_id`), `silver.ticket_sale` (`sale_at`, `validity_minutes`) a `silver.ticket_sale_status_observation` (čas a stav pozorování). |

## 5. Pokrytí business otázek

Model pokrývá 15 otázek bez závislosti na Golemiu. Znění i číslování vycházejí ze [souboru business otázek](05-business-otazky-final.md#3-otázky-zdroje-a-požadavky-na-bronze).

| # | Business otázka | Potřebné tabulky Silver | Jak odpovědět |
| --- | --- | --- | --- |
| **1 · core** | Na kterých linkách a zastávkách a v jakých hodinách se nejčastěji jezdí načerno v poměru k počtu prodaných jízdenek? | `silver.prepravni_kontrola`, `silver.ticket_sale`, `silver.ticket_sale_status_observation`, `silver.ref_line`, `silver.map_internal_stop_to_pid_node` | Kontroly s přirážkou a úspěšné prodeje agregovat odděleně po lince × hodině a uzlu × hodině, pak vypočítat poměr. Stabilní hotspot určit podle kap. 4. Prodeje bez lokace vykázat za síť. Společný výřez pokrývá leden–červenec 2026. |
| 2 | Ve kterých tarifních pásmech a městských částech se kontroluje nejvíc a kde naopak málo vzhledem k provozu? | `silver.prepravni_kontrola`, `silver.map_internal_stop_to_pid_node`, `silver.pid_stop_group`, `silver.pid_stop`, `silver.pid_stop_zone`, `silver.pid_stop_line`, `silver.map_pid_stop_group_to_city_district`, `silver.ref_city_district` | Přiřadit kontroly k uzlům, pásmům a městským částem. Za oblast vydělit počet kontrol počtem unikátních zastávek nebo počtem linek. Ze seznamu uzlů vyhledat ty bez kontrol. Městské části vyhodnotit po doložení hranic. |
| 3 | Mění se prodej jízdenek a volba prodejního kanálu podle počasí? | `silver.ticket_sale`, `silver.ticket_sale_status_observation`, `silver.ref_sales_channel`, `silver.openmeteo_weather` | Deduplikované úspěšné prodeje spojit s počasím podle UTC hodiny a měřicího bodu. Porovnat počet prodejů a podíl aplikace a automatů při různém počasí. Posun o hodinu vyhodnotit po potvrzení časové zóny. |
| 4 | Jak se liší chování cestujících ve svátky, o víkendech a v turistické sezóně (24h a 72h jízdenky, podíl zahraničních osob při kontrolách)? | `silver.ticket_sale`, `silver.ticket_sale_status_observation`, `silver.ref_ticket_type`, `silver.prepravni_kontrola`, `silver.cestujici`, `silver.ref_holiday`. Pro srovnání s ČSÚ `silver.csu_ubytovani_turismus` | Podle místního data porovnat podíl prodejů jízdenek na 24 a 72 hodin a podíl kontrolovaných se zemí registrace mimo ČR. Výsledky rozdělit na svátky, víkendy a ostatní dny. Měsíční srovnání s ČSÚ vyžaduje souběžnou měsíční řadu. |
| **5 · core** | Jak rychle cestující pohledávky platí, kolik jich využije zvýhodněnou úhradu, kolik končí ve vymáhání či exekuci? Jaká je výtěžnost podle cesty vymáhání? | `silver.prepravni_kontrola`, `silver.pohledavka`, `silver.platba`, `silver.collection_vymahani`, `silver.claim_reklamace_pokuty`, `silver.refund` | Po měsíci kontroly sestavit křivku plných úhrad po 0, 15, 30, 60 a 90 dnech a spočítat zvýhodněné úhrady, vymáhání a exekuce. Výtěžnost porovnat popisně podle cest vymáhání. Platbu přiřadit nejvýše jednomu prokazatelně předcházejícímu kroku. |
| **6 · core** | Které důvody reklamací nejčastěji uspějí, jak dlouho trvá vyřízení a kolik peněz se vrací? Kolik vratek selhalo a proč? | `silver.claim_reklamace_pokuty`, `silver.refund`, `silver.platba`, `silver.ref_payment_method` | Podle důvodu spočítat úspěšnost a dobu vyřízení. Snížení přirážky a částky dokončených vratek vykázat zvlášť. Počty selhaných vratek seskupit podle způsobu původní platby. Zdroj neobsahuje důvod selhání. |
| 7 | Jsou mezi revizory výrazné rozdíly ve výkonu, podílu případů s asistencí policie nebo v podílu reklamací? Kontrolují revizoři i mimo období své platnosti? | `silver.revizor`, `silver.prepravni_kontrola`, `silver.claim_reklamace_pokuty`, `silver.map_internal_stop_to_pid_node`, `silver.pid_stop_group` | Za revizora spočítat kontroly na aktivní den, podíl asistencí policie a podíl reklamací. Datum kontroly porovnat s platností oprávnění. Přes souřadnice uzlů vyhledat kontroly téhož revizora do 10 minut vzdálené přes 5 km. |
| **8 · core** | Kolik je opakovaných černých pasažérů a liší se jejich platební morálka od ostatních? | `silver.cestujici`, `silver.prepravni_kontrola`, `silver.claim_reklamace_pokuty`, `silver.pohledavka`, `silver.platba`, `silver.collection_vymahani` | Určit počet recidivistů podle `passenger_key` a definice z kap. 4. Porovnat jejich podíl plných úhrad a dobu úhrady s ostatními. V jednotném okně sledovat četnost opakování a medián intervalu do další kontroly podle vyřízení první pohledávky. |
| 10 | Která zařízení a kanály mají nejvíc zrušených či vrácených transakcí a jak pozdě dorážejí záznamy o prodeji do databáze? | `silver.ticket_sale`, `silver.ticket_sale_status_observation`, `silver.ref_sales_channel` | Po zařízení a kanálu spočítat jedinečné stornované a vrácené prodeje. Vyhodnotit rozložení zpoždění z prvního zápisu včetně podílů přes 1, 2 a 3 dny. Shluky storen lze přibližně hledat podle času prodeje. |
| **11 · core** | Kolik pokutovaných cestujících mělo v době kontroly mobilní aplikaci a co v ní měli: platnou, neaktivovanou, prošlou, nebo až po kontrole koupenou jízdenku? Odpovídá tomu výsledek jejich reklamací? | `silver.prepravni_kontrola`, `silver.map_app_user_to_passenger`, `silver.app_user`, `silver.app_session`, `silver.app_event`, `silver.ticket_sale`, `silver.ticket_sale_status_observation`, `silver.claim_reklamace_pokuty` | Ověřit existenci potvrzeného účtu k času kontroly a přes relace přejít k událostem a prodejům. Vyhodnotit jeden stav jízdenky na kontrolu podle kap. 4. Připojit výsledek reklamace přes `inspection_case_sk` a zvlášť vykázat počty osob a pokrytí párováním. |
| 12 | Které verze aplikace a operační systémy mají nejvíc neúspěšných plateb a pádů, kde uživatelé opouštějí nákup a jak se to projevuje v hodnocení v obchodech? | `silver.app_session`, `silver.app_event`, `silver.app_store_review`, `silver.ref_store`. Pro odhad tržeb `silver.ticket_sale` | Po verzi a OS porovnat pády, neúspěšné platby, odpad v nákupním trychtýři a hodnocení. Trychtýř počítat po pokusu, případně po relaci. Odhad ztracených tržeb podmínit dostupnou cenou. |
| 13 | Jak se vyvíjí počet aktivních uživatelů aplikace a jejich věrnost podle zdroje registrace a jak fungují push kampaně? | `silver.app_user`, `silver.app_session`, `silver.app_event`, `silver.app_campaign`. Pro odhad expozice `silver.app_user_hist` | Tvořit kohorty podle měsíce a zdroje registrace a měřit 30denní aktivitu a retenci. K doložené relaci kampaně přiřadit nákup do 24 hodin. Únavu z push lze odhadnout, protože seznam skutečných příjemců není dostupný. |
| 14 | Které provozní systémy a procesy DPP vytvářejí nejvíc vadných záznamů a jaký mají finanční dopad? | `meta.dq_rule`, `meta.dq_results`, `meta.dq_issue`, `silver.quarantine_<tabulka>` | Podle systému, pravidla a období oddělit počet nálezů, dotčených řádků a jejich částky. Při více nálezech na stejném řádku počítat částku jednou. Kanál, zařízení či revizora dohledat v dotčené tabulce přes klíč a verzi řádku. |
| 15 | Kolik pokutovaných cestujících si do 30 a 90 dní po kontrole založí účet v aplikaci nebo v ní začne pravidelně kupovat jízdenky? Liší se to podle způsobu vyřízení přirážky (na místě, vymáhání, reklamace)? Mají tito zákazníci méně dalších kontrol bez jízdenky? | `silver.prepravni_kontrola`, `silver.pohledavka`, `silver.platba`, `silver.collection_vymahani`, `silver.claim_reklamace_pokuty`, `silver.map_app_user_to_passenger`, `silver.app_user`, `silver.app_session`, `silver.app_event`, `silver.ticket_sale`, `silver.ticket_sale_status_observation` | U spárovaných osob sledovat registrace, opakované úspěšné nákupy a další kontroly do 30 a do 90 dnů. Výsledky rozdělit podle způsobu vyřízení přirážky. Pro každé okno použít samostatnou kohortu s úplným pokrytím. |
| 16 | Jaká jsou hlavní témata podnětů a stížností cestujících? Jak se jejich podíl mění po měsících? Jak rychle DPP odpovídá a liší se to podle tématu nebo linky? Týkají se stížnosti na revizory častěji případů, které skončily reklamací? | `silver.podnet_cestujiciho`, `silver.ref_submission_category`, `silver.ref_submission_subcategory`, `silver.ref_line`, `silver.prepravni_kontrola`, `silver.claim_reklamace_pokuty` | Po měsíci podání, tématu a lince spočítat podíly podnětů a čas od podání do vyřízení. Stížnosti na revizory porovnat s reklamovanými kontrolami po lince a měsíci. Přímá vazba podnětu na kontrolu ve zdroji chybí. |

## 6. Předání do Bronze a ověření

| Odpovídá | Co ověřit před nasazením nebo zveřejněním výsledku |
| --- | --- |
| Bronze + S2 | Zachovat obě plné dávky `APP_USER` a dostupné verze `TICKET_SALE` s ID a časem dávky. Pro prodeje před druhým během ověřit použitelnost `UPDATED_AT` jako watermarku a zdůvodnit překryv. Potvrdit zdrojovou zónu Azure SQL a význam časů zápisu a změny. |
| Bronze + S3 | Zachovat datum obou snímků GTFS. Ověřit vazbu 109 doložených názvů na uzly PID, pokrytí GTFS po změně jízdních řádů a dostupnost hranic MČ, potřebných let svátků a měsíční řady ČSÚ. |
| S1 + S4 | Potvrdit konečný stav vymáhání a dostupnost plateb po předání, jmenovatel výtěžnosti, dopad částečných reklamací a hranici pro posouzení lhůty reklamace. |
| S2 + S4 | Potvrdit význam událostí storna a vratky, délku hledaného období pro Q11 a pravidla pro případy, kdy je účet evidován až po kontrole. |
| S3 + S4 | Pro průkaznost hotspotu stanovit minimální počet prodejů v hodnocené skupině. |
| Vedení Silver guildy | Ověřit všech pět core cest. Stejné testovací ID musí dát stejný HMAC na obou stranách vazby. Časové spojení musí vrátit nejvýše jednu verzi. Po přidání mapování se počet prodejů a kontrol nesmí zvýšit a víc kroků vymáhání nesmí změnit součet plateb ani vratek. |

## Podklady

- [Rozdělení domén](Výstupy%20analýzy/Milnik3/Rozdeleni_DB_Okruhu.md) a [business otázky](05-business-otazky-final.md)
- [Kontroly a pohledávky](Výstupy%20analýzy/Milnik3/DB%20-%20Přepravní%20kontroly,%20pohledávky%20a%20kvalita%20dat.md), [mobilní aplikace a prodej](Výstupy%20analýzy/Milnik3/DB%20-%20mobilní%20aplikace%20a%20prodej%20jízdenek_V1.md) a [doprava a kontext](Výstupy%20analýzy/Milnik3/DB%20-%20Doprava,%20prostorové%20a%20časové%20souvislosti.md)
- [Business definice S4](Výstupy%20analýzy/Milnik3/Business_definice.md), [fyzické schéma Fabric SQL](Podklady%20a%20materialy/source_database_schema.md) a [otevřené body z kontroly výstupů](Otevřené%20body%20z%20výstupů%20-%20milník3.md)
