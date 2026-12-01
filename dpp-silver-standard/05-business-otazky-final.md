# Soubor business otázek pro Silver a požadavky na Bronze

**Guilda Silver · verze 1.0 (návrh) · 1. 12. 2026**

Dokument je výstup Silver I pro milník 4 (7. 12.). Obsahuje **15 business otázek**. U každé otázky uvádí zdroje dat a požadavky na Bronze.

**Rozhodnutí, ze kterých dokument vychází:**
- **Golemio API (real-time) vyškrtáváme.** Pracujeme jen se statickými, historickými daty: interní databáze, GTFS, seznam zastávek, otevřená data, počasí a svátky.
- **Vycházíme z otázek DPP v zadání.** Bereme všechny, které nepotřebují Golemio, tj. otázky 1–8 a 10–13. Otázku 9 (stížnosti vs. skutečná zpoždění) vynecháváme, protože bez Golemia nejde zodpovědět.
- **Doplňujeme 3 vlastní otázky (14–16)** nad stejnými statickými daty.
- Číslování otázek DPP odpovídá zadání.

Ke každé otázce DPP je kromě původního znění **rozšíření guildy Silver**. Rozšíření převádí otázku z popisu („kolik, kde“) na rozhodnutí („co s tím má DPP udělat“).

**Priorita** (podle vzoru „core / optional“ ze Silver table catalog):
- **core** je povinná pro všechny squady: otázky 5 a 11 (na nich lektor ověřuje model) a otázky 1, 6, 8 (stejné tabulky a definice z prezentace DPP).
- **optional** si squad vybírá podle svého zaměření. Data pro ni Bronze načítá pro všechny.

Údaje označené *(k ověření)* jsou předpoklady. Potvrdí je profilování Bronze. Pokud se nepotvrdí, otázka se zúží a důvod zapíšeme do README.

---

## 1. Značení zdrojů

| Značka | Zdroj | Obsah |
|---|---|---|
| **[F]** | Fabric SQL `SQL_4IT433` | CESTUJICI, REVIZOR, PREPRAVNI_KONTROLA, POHLEDAVKA, PLATBA, COLLECTION_VYMAHANI, CLAIM_REKLAMACE_POKUTY, REFUND, PODNET_CESTUJICIHO |
| **[A]** | Azure SQL `sqdb4it433` (schéma `src`) | TICKET_SALE, APP_USER, APP_SESSION, APP_EVENT, APP_CAMPAIGN, APP_STORE_REVIEW |
| **[G]** | PID GTFS | agency, routes, route_sub_agencies, stops |
| **[P]** | PID seznam zastávek | uzly, tarifní pásma, souřadnice, linky obsluhující zastávku *(k ověření)* |
| **[D]** | opendata.praha.eu | hranice městských částí |
| **[W]** | Open-Meteo (historické) | hodinové počasí pro Prahu za období interních dat |
| **[H]** | Nager.Date | státní svátky ČR |
| **[C]** | ČSÚ | návštěvnost ubytovacích zařízení v Praze |

---

## 2. Přehled otázek

| # | Téma | Rozšíření guildy Silver v jedné větě | Zdroje | Priorita |
|---|---|---|---|---|
| 1 | Jízda načerno vůči prodejům | Které hotspoty se opakují stabilně měsíc po měsíci | F, A, G | core |
| 2 | Kontroly podle pásem a MČ | Index pokrytí a uzly bez jediné kontroly | F, P, G, D | optional |
| 3 | Prodej a kanál podle počasí | Prahy počasí a posun kanálu z automatu do aplikace | A, W | optional |
| 4 | Svátky, víkendy, turistická sezóna | Turistický index z dat DPP ověřený vůči ČSÚ | A, F, H, C | optional |
| 5 | Úhrada pohledávek a vymáhání | Křivka úhrady a mezní výnos každého kroku vymáhání | F | core |
| 6 | Reklamace a vratky | Ztracený výnos, dodržení lhůt, selhání vratek podle způsobu platby | F | core |
| 7 | Výkon revizorů | Normalizovaný výkon a nemožné přesuny revizorů | F, G, P | optional |
| 8 | Recidivisté a platební morálka | Odrazuje rychlé vymáhání od opakování? | F | core |
| 10 | Storna a pozdní zápis prodejů | Okno přírůstkového načítání a výpadky zařízení | A | optional |
| 11 | Aplikace v době kontroly | Pokuty, kterým šlo předejít, a konzistence reklamací | F, A | core |
| 12 | Verze aplikace, pády, recenze | Nákupní trychtýř podle verze a ztracené tržby | A | optional |
| 13 | Aktivní uživatelé a kampaně | Kohortní retence a únava z push notifikací | A | optional |
| 14 | **Vlastní:** Spolehlivost provozních systémů DPP | Které systémy a procesy vyrábějí vadná data a co to stojí | F, A | optional |
| 15 | **Vlastní:** Mění přirážka chování cestujícího? | Stane se z pokutovaného zákazník aplikace? | F, A | optional |
| 16 | **Vlastní:** O čem si cestující stěžují | Témata podnětů a rychlost odpovědi DPP | F, G | optional |

---

## 3. Otázky, zdroje a požadavky na Bronze

### Otázka 1 – Hotspoty jízdy načerno · `core`
**Zadání DPP:** Na kterých linkách a zastávkách a v jakých hodinách se nejčastěji jezdí načerno v poměru k počtu prodaných jízdenek?

**Rozšíření:** Které kombinace *linka × hodina* patří mezi 5 % s nejvyšším poměrem a **opakují se v nejméně 4 z 8 měsíců**? Liší se hotspoty mezi pracovním dnem a víkendem?

**Proč:** Revizory má smysl plánovat jen na místa, kde je problém trvalý. Jednorázový výkyv plánování nepomůže.

- **Tabulky:** [F] PREPRAVNI_KONTROLA · [A] TICKET_SALE · [G] routes, stops
- **Bronze:** zachovat lokaci kontroly a prodeje přesně ve tvaru zdroje. Mapování na GTFS dělá Silver.
- **Pozor:** prodej v aplikaci a SMS nemusí mít lokaci *(k ověření)*. V tom případě se poměr počítá na úrovni hodiny za celou síť.

### Otázka 2 – Index pokrytí kontrolami · `optional`
**Zadání DPP:** Ve kterých tarifních pásmech a městských částech se kontroluje nejvíc a kde naopak málo vzhledem k provozu?

**Rozšíření:**
- **Index pokrytí** pro pásmo a MČ: počet kontrol na zastávku a na linku, která v oblasti zastavuje.
- Kolik uzlů za celé období **nemělo ani jednu kontrolu**?

**Proč:** Nekontrolovaná místa jsou pro cestující bez jízdenky bezpečná. Odhalí je jen index, který zohlední velikost sítě v oblasti.

- **Tabulky:** [F] PREPRAVNI_KONTROLA · [P] seznam zastávek · [G] stops · [D] hranice MČ
- **Bronze:** seznam zastávek PID s pásmy, souřadnicemi a linkami; hranice MČ jednorázově jako GeoJSON.
- **Pozor:** Golemio ani `stop_times` nepoužíváme. Provoz proto měříme statickým ukazatelem: počtem zastávek a linek v oblasti. Pokud seznam zastávek linky neobsahuje *(k ověření)*, použijeme jen počet zastávek.

### Otázka 3 – Počasí a prodejní kanály · `optional`
**Zadání DPP:** Mění se prodej jízdenek a volba prodejního kanálu podle počasí?

**Rozšíření:**
- Kategorie počasí s **prahy**: déšť nad 1 mm/h, mráz pod 0 °C, horko nad 30 °C.
- Mění se v nich podíl aplikace na úkor automatů?
- Projeví se déšť v prodeji **ve stejné hodině, nebo s hodinovým zpožděním**?

**Proč:** Výsledek je podklad pro servis automatů. Zároveň ukáže, jestli aplikace slouží jako záloha za špatného počasí.

- **Tabulky:** [A] TICKET_SALE · [W] Open-Meteo
- **Bronze:** Open-Meteo stáhnout **jednou jako historický archiv** za 1. 1. – 1. 8. 2026. Parametr `timezone` vynechat, výsledek je pak v UTC.

### Otázka 4 – Turistický index · `optional`
**Zadání DPP:** Jak se liší chování cestujících ve svátky, o víkendech a v turistické sezóně (24h a 72h jízdenky, podíl zahraničních osob při kontrolách)?

**Rozšíření:**
- Sestavit z vlastních dat DPP měsíční **turistický index**: podíl 24h a 72h jízdenek a podíl zahraničních osob při kontrolách.
- Index ověřit korelací s návštěvností ubytování z ČSÚ.
- Které svátky se chovají jako víkend a které ne?

**Proč:** Index, který sedí s ČSÚ, může DPP sledovat průběžně z vlastních dat. Nemusí čekat na statistiku.

- **Tabulky:** [A] TICKET_SALE · [F] PREPRAVNI_KONTROLA, CESTUJICI · [H] Nager.Date · [C] ČSÚ
- **Bronze:** Nager.Date pro rok 2026 jednou; ČSÚ měsíční údaje za Prahu jednorázově.
- **Pozor:** zemi osoby určuje sloupec `PERSON_REGISTRATION` *(k ověření)*.

### Otázka 5 – Křivka úhrady a mezní výnos vymáhání · `core`
**Zadání DPP:** Jak rychle cestující pohledávky platí, kolik jich využije zvýhodněnou úhradu, kolik končí ve vymáhání či exekuci? Jaká je výtěžnost podle cesty vymáhání?

**Rozšíření:**
- **Kohortní křivka úhrady:** podíl uhrazených pohledávek po 0, 15, 30, 60 a 90 dnech podle měsíce kontroly.
- **Mezní výnos kroku vymáhání:** kolik korun přinese další krok (upomínka, výzva, exekuce) oproti pohledávkám, které na předchozím kroku skončily.

**Proč:** Ukáže se, od kterého kroku se vymáhání přestává vyplácet a kde má smysl propagovat zvýhodněnou úhradu.

- **Tabulky:** [F] POHLEDAVKA, PLATBA, COLLECTION_VYMAHANI, PREPRAVNI_KONTROLA
- **Bronze:** zachovat všechny stavy a kroky vymáhání beze změny. Zachovat oba klíče `_sk` i `_id`, protože vazby ve zdroji vedou přes `_sk`.
- **Definice:** výtěžnost a nevymahatelná pohledávka podle standardu Silver.

### Otázka 6 – Cena reklamací · `core`
**Zadání DPP:** Které důvody reklamací nejčastěji uspějí, jak dlouho trvá vyřízení a kolik peněz se vrací? Kolik vratek selhalo a proč?

**Rozšíření:**
- Kolik **výnosu** ztrácí DPP uznanými reklamacemi?
- Kolik reklamací se vyřídí **po lhůtě** *(lhůta k ověření)*?
- Selhávají vratky častěji podle **způsobu původní platby**?

**Proč:** Reklamace se tak dají řídit jako náklad. Odhalí se také technická příčina selhaných vratek.

- **Tabulky:** [F] CLAIM_REKLAMACE_POKUTY, REFUND, PLATBA
- **Bronze:** žádný požadavek nad rámec úplné kopie Fabric SQL.

### Otázka 7 – Normalizovaný výkon a nemožné přesuny revizorů · `optional`
**Zadání DPP:** Jsou mezi revizory výrazné rozdíly ve výkonu, podílu případů s asistencí policie nebo v podílu reklamací? Kontrolují revizoři i mimo období své platnosti?

**Rozšíření:**
- Výkon počítat **na aktivní den**, tj. den s aspoň jednou kontrolou.
- Za odlehlé označit revizory, jejichž podíl reklamací se od průměru liší o víc než 2 směrodatné odchylky.
- Najít **nemožné přesuny**: dvě kontroly téhož revizora do 10 minut na zastávkách vzdálených přes 5 km.

**Proč:** Odlehlé hodnoty jsou podklad pro školení. Nemožné přesuny a kontroly mimo platnost ukazují na chybu v datech, nebo na zneužití.

- **Tabulky:** [F] REVIZOR, PREPRAVNI_KONTROLA, CLAIM_REKLAMACE_POKUTY · [G] routes · [P] souřadnice zastávek
- **Bronze:** zachovat platnost revizora beze změny. Prázdné `valid_to` znamená „platí dosud“.

### Otázka 8 – Odrazuje vymáhání od opakování? · `core`
**Zadání DPP:** Kolik je opakovaných černých pasažérů a liší se jejich platební morálka od ostatních?

**Rozšíření:**
- Za kolik dní se recidivista vrací? Měří se jako medián intervalu mezi kontrolami.
- Mají osoby, jejichž první pohledávka skončila **zaplacením na místě**, menší pravděpodobnost další kontroly než osoby, jejichž první pohledávka **šla do vymáhání**?

**Proč:** Otázka ověří, jestli přirážka odrazuje od další jízdy načerno, nebo je jen příjmem.

- **Tabulky:** [F] CESTUJICI, PREPRAVNI_KONTROLA, POHLEDAVKA, PLATBA, COLLECTION_VYMAHANI, CLAIM_REKLAMACE_POKUTY
- **Bronze:** osobní údaje v CESTUJICI nezměněné, s omezeným přístupem. Pseudonymizace proběhne až v Silver a potřebuje původní hodnoty.

### Otázka 10 – Storna, pozdní zápisy a okno načítání · `optional`
**Zadání DPP:** Která zařízení a kanály mají nejvíc zrušených či vrácených transakcí a jak pozdě dorážejí záznamy o prodeji do databáze?

**Rozšíření:**
- Jaký podíl záznamů dorazí **po 1, 2 a 3 dnech**? Z toho plyne doporučené okno přírůstkového načítání pro Bronze.
- Tvoří storna **shluky**, tj. mnoho storen na jednom zařízení v krátké době? To by ukazovalo na technický výpadek.

**Proč:** Otázka je obchodní i datově-inženýrská. Výsledek přímo nastaví náš ingest.

- **Tabulky:** [A] TICKET_SALE
- **Bronze:** zachovat **oba** časy (prodej i zápis do databáze) beze změny. Při druhém načtení přidat nové verze změněných řádků a nepřepisovat je.

### Otázka 11 – Pokuty, kterým šlo předejít · `core`
**Zadání DPP:** Kolik pokutovaných cestujících mělo v době kontroly mobilní aplikaci a co v ní měli: platnou, neaktivovanou, prošlou, nebo až po kontrole koupenou jízdenku? Odpovídá tomu výsledek jejich reklamací?

**Rozšíření:**
- Kolik pokutovaných mělo **koupenou, ale neaktivovanou** jízdenku a jak dlouho před kontrolou ji koupili?
- Kolik jízdenek bylo **aktivováno nebo koupeno do 5 minut po kontrole**?
- Jsou výsledky reklamací konzistentní? Například: jsou reklamace jízdenek koupených až po kontrole zamítnuté?

**Proč:** Výsledek je podklad pro úpravu aplikace (připomenutí aktivace) a pro jednotná pravidla posuzování reklamací.

- **Tabulky:** [F] PREPRAVNI_KONTROLA, CESTUJICI, CLAIM_REKLAMACE_POKUTY · [A] APP_USER, APP_EVENT, TICKET_SALE
- **Bronze:** identifikační údaje v CESTUJICI i APP_USER nezměněné, s omezeným přístupem. U každého zdroje evidovat časovou zónu.
- **Pozor:** vazba osoba ↔ uživatel aplikace není zdokumentovaná. Je to priorita profilování.

### Otázka 12 – Nákupní trychtýř podle verze aplikace · `optional`
**Zadání DPP:** Které verze aplikace a operační systémy mají nejvíc neúspěšných plateb a pádů, kde uživatelé opouštějí nákup a jak se to projevuje v hodnocení v obchodech?

**Rozšíření:**
- **Nákupní trychtýř** podle verze: zahájení nákupu → platba → úspěch.
- Odhad **ztracených tržeb** z opuštěných nákupů.
- Jak rychle po vydání problémové verze přibudou recenze s 1–2 hvězdičkami?

**Proč:** Opravy aplikace lze řadit podle peněz, ne podle počtu stížností.

- **Tabulky:** [A] APP_SESSION, APP_EVENT, APP_STORE_REVIEW (+ TICKET_SALE pro cenu)
- **Bronze:** APP_EVENT načítat po částech v přiděleném termínu. Zachytit schema drift.

### Otázka 13 – Retence a únava z push notifikací · `optional`
**Zadání DPP:** Jak se vyvíjí počet aktivních uživatelů aplikace a jejich věrnost podle zdroje registrace a jak fungují push kampaně?

**Rozšíření:**
- **Kohortní retence** podle měsíce a zdroje registrace.
- U kampaní podíl nákupů do 24 h po notifikaci.
- Klesá aktivita uživatelů, kteří dostali víc notifikací (**únava z push**)?

**Proč:** Výsledek je podklad pro rozpočet akvizice a pro frekvenci kampaní.

- **Tabulky:** [A] APP_USER, APP_SESSION, APP_EVENT, APP_CAMPAIGN
- **Pozor:** vazba události na kampaň je *(k ověření)*. Aktivní uživatel = aspoň jedna relace za posledních 30 dní.

### Otázka 14 (vlastní) – Spolehlivost provozních systémů DPP · `optional`
**Otázka:** Které provozní systémy a procesy DPP vytvářejí nejvíc vadných záznamů a jaký mají finanční dopad? Sledujeme například:
- platby bez pohledávky;
- platby vyšší, než odpovídá přirážce a nákladům vymáhání;
- vratky bez uznané reklamace;
- kontroly mimo platnost revizora;
- prodeje zapsané do databáze se zpožděním;
- duplicitní osoby.

U každé vady zjistíme, kolik je případů, kolik korun se jich týká a ve kterém kanálu, u kterého zařízení nebo revizora a v jakém období vznikají.

**Proč:** Vedení se dozví, kterým číslům ze svých systémů může věřit a kde ztrácí peníze kvůli procesu, ne kvůli cestujícím. Pro projekt je to zároveň **katalog nalezených vad** a DQ report, které zadání požaduje k milníku 6.

- **Tabulky:** všechny tabulky [F] a [A]; výsledky DQ pravidel a karantény ze Silver
- **Bronze:** nic neopravovat ani nefiltrovat. Vadné řádky musí v Bronze zůstat přesně tak, jak přišly.
- **Pozor:** syntetická data obsahují vady záměrně (zadání). Otázka zároveň dokládá, že jsme je našli.

### Otázka 15 (vlastní) – Mění přirážka chování cestujícího? · `optional`
**Otázka:** Kolik pokutovaných cestujících si **do 30 a 90 dní po kontrole** založí účet v aplikaci nebo v ní začne pravidelně kupovat jízdenky? Liší se to podle způsobu vyřízení přirážky (na místě, vymáhání, reklamace)? Mají tito zákazníci méně dalších kontrol bez jízdenky?

**Proč:** Ukáže se, jestli kontrola dělá z černého pasažéra platícího zákazníka. Pokud ano, DPP může při kontrole přímo nabízet aplikaci, například QR kódem na dokladu o přirážce.

- **Tabulky:** [F] PREPRAVNI_KONTROLA, CESTUJICI, POHLEDAVKA, PLATBA, COLLECTION_VYMAHANI · [A] APP_USER, TICKET_SALE
- **Bronze:** stejné jako u otázky 11. Navíc potřebujeme datum registrace v APP_USER.
- **Pozor:** otázka pokrývá jen osoby spárované s účtem v aplikaci a kontroly, po kterých zbývá v datech aspoň 30 dní.

### Otázka 16 (vlastní) – O čem si cestující stěžují · `optional`
**Otázka:**
- Jaká jsou hlavní témata podnětů a stížností cestujících? Například zpoždění, chování personálu, revizoři, jízdenky a aplikace, čistota, informace.
- Jak se jejich podíl mění po měsících?
- Jak rychle DPP odpovídá a liší se to podle tématu nebo linky?
- Týkají se stížnosti na revizory častěji případů, které skončily reklamací?

**Proč:** Péče o cestující dostane přehled, na co se zaměřit a kde nestíhá odpovídat. Témata se dají propojit s otázkami 7 (revizoři) a 12 (aplikace).

- **Tabulky:** [F] PODNET_CESTUJICIHO (+ PREPRAVNI_KONTROLA, CLAIM_REKLAMACE_POKUTY) · [G] routes
- **Bronze:** volný text podnětu nezměněný, s omezeným přístupem. Maskování osobních údajů v textu proběhne až v Silver.
- **Pozor:** pokud zdroj nemá kategorii podnětu *(k ověření)*, témata odvodíme z klíčových slov. Pravidla zapíšeme jako číselník v Silver.

---

## 4. Souhrnná matice pro Bronze

| Zdroj | Tabulky / data | Otázky | Jak a jak často |
|---|---|---|---|
| Fabric SQL | všech 9 tabulek | 1, 2, 4–8, 11, 14, 15, 16 | jednou, plné načtení (hotovo) |
| Azure SQL | TICKET_SALE | 1, 3, 4, 10, 11, 12, 14, 15 | 2× za kurz; velké tabulky jen v přiděleném termínu, lze po částech |
| Azure SQL | APP_USER, APP_SESSION, APP_EVENT, APP_CAMPAIGN, APP_STORE_REVIEW | 11, 12, 13, 14, 15 | 2× za kurz |
| GTFS | agency, routes, route_sub_agencies, stops | 1, 2, 7, 16 | statický soubor; počet stažení podle standardu Bronze, každé s datem stažení |
| PID seznam zastávek | uzly, pásma, souřadnice, linky | 2, 7 | jednorázově |
| opendata.praha.eu | hranice MČ (GeoJSON) | 2 | jednorázově |
| Open-Meteo | hodinové počasí, historický archiv 1. 1. – 1. 8. 2026 | 3 | jednorázově, v UTC |
| Nager.Date | svátky 2026 | 4 | jednorázově |
| ČSÚ | návštěvnost ubytování (Praha, měsíčně) | 4 | jednorázově |

**Společné požadavky na Bronze:**
1. Na každém řádku jsou technické sloupce `_source`, `_ingested_at` (UTC) a `_run_id`. Zápis je append-only, obsah se nemění.
2. Oba klíče `_sk` i `_id` zůstávají beze změny.
3. Časy zůstávají beze změny a časová zóna zdroje se zapisuje do `meta`. Fabric SQL je v Europe/Prague, Azure SQL je k ověření.
4. Osobní údaje (CESTUJICI, APP_USER, PODNET_CESTUJICIHO) zůstávají nezměněné, s omezeným přístupem. Pseudonymizace proběhne až v Silver.
5. Druhé načtení Azure SQL nesmí přepsat první. Verze řádků se musí zachovat kvůli stornům (otázka 10).
6. Vadné řádky se neopravují ani nefiltrují (otázka 14).
7. Surové soubory a odpovědi API se ukládají do Files. Každé stažení se zapisuje do logu.

**Co Silver pro otázky nepotřebuje:**
- Golemio (polohy, odjezdy, mimořádnosti);
- GTFS `stop_times`, `trips`, `calendar`;
- roční statistiky PID.

---

## 5. Otevřené body k profilování

1. Vazba CESTUJICI ↔ APP_USER: přes e-mail, přes jméno a datum narození, nebo přes CRM ID? Na ní stojí otázky 11 a 15.
2. Má kontrola a prodej lokaci (zastávku, linku)? Na tom stojí otázky 1, 2 a 7.
3. Časová zóna Azure SQL.
4. Nese APP_EVENT identifikátor kampaně (otázka 13) a verzi aplikace (otázka 12)?
5. Mají podněty kategorii, linku a datum odpovědi DPP (otázka 16)?
6. Obsahuje seznam zastávek PID linky, které zastávku obsluhují (otázka 2)?
