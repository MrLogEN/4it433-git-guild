| Model | Výhody | Nevýhody | Závěr |
|---|---|---|---|
| **3NF (Inmon, T10)** | Tabulky odpovídají entitám DPP, jako jsou kontroly, pohledávky a platby. Každá entita má jasné klíče a vazby. Model zachovává detail zdrojových záznamů. | Analytické dotazy mohou vyžadovat více spojení. Při spojení plateb a kroků vymáhání je potřeba ohlídat, aby se částky nezapočítaly vícekrát. | **Zvolený model pro Silver.** Odpovídá požadavku na vyčištěná, propojená a historizovaná data a navazuje na strukturu Fabric SQL. |
| **Data Vault 2.0 (T11)** | Dobře zachycuje historii, původ záznamů a vazby mezi více zdroji. Nové zdroje lze přidávat bez rozsáhlých změn stávajících tabulek. | Huby, linky a satelity zvyšují počet tabulek i pracnost implementace. Pro čitelné analytické dotazy by byly potřeba další pomocné struktury. | Pro rozsah projektu by přinesl více práce při implementaci i dotazování. |
| **Kimball (T12)** | Fakta a sdílené dimenze usnadňují agregace a dotazy pro reporting. SCD2 umožňuje sledovat změny dimenzí v čase. | Návrh faktů a dimenzí přidává transformační práci. Jednoduché dotazy často předpokládají předpočítanou logiku, například určení stavu jízdenky v čase kontroly. | Vhodný pro reportingovou vrstvu Gold, která je mimo rozsah projektu. |

## Výstupy analýzy

- [T10 – 3NF (Inmon)](V%C3%BDstupy%20anal%C3%BDzy/Silver_T10_3NF_tym4_v3.pdf)
- [T11 – Data Vault 2.0](V%C3%BDstupy%20anal%C3%BDzy/Silver_T11_DataVault.pdf)
- [T12 – Kimball](V%C3%BDstupy%20anal%C3%BDzy/T12_Kimball_Silver.pdf)
- [T13 – Návrh pravidel Silver](V%C3%BDstupy%20anal%C3%BDzy/N%C3%A1vrh%20pravidel%20Silver%20%E2%80%93%20t%C3%BDm%20T13.pdf)
