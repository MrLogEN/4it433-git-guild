# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "jupyter",
# META     "jupyter_kernel_name": "python3.12"
# META   }
# META }

# MARKDOWN ********************

# # nb_silver_cestujici
#
# Vzor Silver notebooku podle standardu Silver V2 (kapitoly v závorkách), `standards/silver.md` a
# `standards/governance.md`. Čistý Python (polars), společné funkce z `nb_common`. Čte jen z Bronze, ke zdroji se
# nepřipojuje.
#
# 1. Zapíše pravidla DQ tabulky (`RULES`) do `meta.dq_rule`. Každé má kód, podmínku, závažnost, reakci
#    a odpovědnou doménu (kap. 5.1).
# 2. Načte `bronze.cestujici`. Zpracuje jen dávky, jejichž běh je v `meta.run_log` dokončený (kap. 1.3), a jejich
#    `_run_id` zapíše do `meta.run_log.input_run_ids` (kap. 2.3). Tabulka je z Fabric SQL, takže se Silver sestaví
#    celá znovu z Bronze (kap. 4.3). U tabulek z Azure SQL se čte od watermarku (`get_watermark`), deduplikuje
#    přes `latest_per_key(..., version_column=...)` a zapisuje přes MERGE (`write_silver(..., keys=...)`).
# 3. Ověří, že každý sloupec má metodu z klasifikace (`templates/classification_cestujici.yml`). Sloupec bez metody
#    ukončí běh chybou (governance, pravidlo 4).
# 4. Vyčistí text a převede čas ze zóny zdroje (`meta.sources`) do UTC. Neexistující a dvojznačnou hodinu při
#    změně času označí pravidly `dst_nonexistent_hour` a `dst_repeated_hour` (kap. 3.3). U neověřené zóny zachová
#    původní hodnotu v `created_at_raw` a nastaví `_tz_verified = false` (kap. 3.2).
# 5. Vyhodnotí DQ pravidla nad původními hodnotami, ještě před pseudonymizací. Vyřazené řádky jdou do
#    `silver.quarantine_cestujici`, nálezy do `meta.dq_results` a `meta.dq_issue` (kap. 5).
# 6. Pseudonymizuje a zobecní osobní sloupce podle klasifikace. HMAC klíč čte z Key Vault, nikdy není v parametrech.
#    Formát HMAC je `["v1", domain, hodnota]` (kap. 7.2), `PERSON_SK` jako celé číslo bez úvodních nul.
# 7. Nechá jeden řádek na `passenger_key` (kap. 4.3, nález `dup_tiebreak`) a ověří objem dávky (`volume_anomaly`).
# 8. Zapíše `silver.cestujici` a řádek do `meta.run_log`. Při chybě zapíše `FAILED` a skončí chybou, aby selhala
#    i pipeline. Text původní výjimky nevypisuje, může obsahovat osobní údaj (governance kap. 2, pravidlo 8).

# CELL ********************

import polars as pl

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }

# PARAMETERS CELL ********************

lakehouse = "lh_team_00"  # lakehouse týmu
run_id = ""  # @pipeline().RunId, při ručním spuštění prázdné = nové uuid4
key_vault_url = ""  # https://<nazev>.vault.azure.net/ (adresa není tajná, klíč ano)
hmac_secret_name = ""  # název tajemství s HMAC klíčem v Key Vault

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }

# CELL ********************

# MAGIC %run nb_common

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }

# CELL ********************

common = globals()["common"]  # funkce z nb_common (%run výše), přes globals() kvůli lintu (ruff F821)

SOURCE = "fabric_sql"
SOURCE_TABLE = "bronze.cestujici"
TARGET = "silver.cestujici"
KEY = ["passenger_key"]  # zrno podle katalogu Silver: záznam osoby, passenger_key z PERSON_SK
OWNER_DOMAIN = "doplňte"  # odpovědná doména pravidel podle registru pravidel DQ (V2 kap. 5.1)

# Pravidla DQ tabulky, zapíší se do meta.dq_rule. expression je SQL podmínka pravdivá u vadného řádku nad
# původními hodnotami. Pravidla bez expression vyhodnocují funkce z nb_common (flag_time, latest_per_key,
# check_volume). Závažnost: warning, quarantine, block (V2 kap. 11.1). Reakce: warning, set_null, quarantine,
# stop (V2 kap. 5.2).
RULES = [
    {"rule_id": "pk_missing", "column_name": "person_sk", "description": "Chybí PERSON_SK, klíč cestujícího",
     "severity": "quarantine", "action": "quarantine", "expression": "person_sk IS NULL"},
    {"rule_id": "key_incomplete", "column_name": "document_id", "severity": "warning", "action": "warning",
     "description": "Chybí číslo dokladu, document_key je NULL", "expression": "document_id IS NULL"},
    {"rule_id": "birthdate_out_of_range", "column_name": "person_birthdate",
     "description": "Datum narození před rokem 1900 nebo po vytvoření záznamu", "severity": "warning",
     "action": "set_null",
     "expression": "person_birthdate < DATE '1900-01-01' OR person_birthdate > CAST(created_at AS DATE)"},
    {"rule_id": "dst_nonexistent_hour", "column_name": "created_at", "severity": "warning", "action": "warning",
     "description": "Čas vytvoření v hodině, která při přechodu na letní čas neexistuje"},
    {"rule_id": "dst_repeated_hour", "column_name": "created_at", "severity": "warning", "action": "warning",
     "description": "Čas vytvoření v hodině, která se při přechodu na zimní čas opakuje"},
    {"rule_id": "dup_tiebreak", "column_name": "passenger_key", "severity": "warning", "action": "warning",
     "description": "Víc rozdílných záznamů osoby, rozhodlo pomocné kritérium"},
    {"rule_id": "volume_anomaly", "severity": "block", "action": "stop",
     "description": "Počet řádků k zápisu mimo očekávaný rozsah dávky"},
]
RULES = [rule | {"target_table": TARGET, "owner_domain": OWNER_DOMAIN} for rule in RULES]

# Metoda pro každý sloupec Bronze podle templates/classification_cestujici.yml. Při změně YAML upravte i tady.
METHODS = {
    "person_sk": "hash",
    "person_crm_id": "drop",
    "person_full_name": "drop",
    "person_firstname": "drop",
    "person_surname": "drop",
    "person_birthdate": "generalize",
    "person_registration": "keep",
    "person_address": "generalize",
    "document_type": "keep",
    "document_id": "hash",
    "created_at": "keep",
    "_source": "keep",
    "_ingested_at": "keep",
    "_run_id": "keep",
}

common.use_lakehouse(lakehouse)
run_id, started_at, _ = common.start_run(run_id)

log = {"run_id": run_id, "source_id": SOURCE_TABLE, "target_table": TARGET, "started_at": started_at,
       "status": "FAILED"}
try:
    common.register_dq_rules(RULES)
    df = common.read_bronze(SOURCE_TABLE)  # ověří i dokončení běhů Bronze v meta.run_log
    log["rows_source"] = df.height
    log["input_run_ids"] = common.input_run_ids(df)
    missing = sorted(set(df.columns) - METHODS.keys())
    if missing:
        raise ValueError(f"Sloupce bez klasifikace: {missing}. Doplňte je do YAML a do METHODS.")

    # Čištění a čas: zóna zdroje z meta.sources, v kódu napevno není (V2 kap. 3)
    tz, tz_verified = common.source_timezone(SOURCE)
    text_columns = [c for c, dtype in df.schema.items() if dtype == pl.String and not c.startswith("_")]
    df = df.with_columns([common.clean_text(c) for c in text_columns])
    created_type = df.schema["created_at"]  # Fabric SQL: timestamp, Azure SQL: text (nvarchar), funguje obojí
    df = common.flag_time(df, "created_at", tz)
    if not tz_verified:  # původní hodnota zůstane do ověření zóny (V2 kap. 3.2)
        df = df.with_columns(common.keep_raw("created_at", created_type), pl.lit(False).alias("_tz_verified"))
    df = df.with_columns(common.to_utc("created_at", tz, created_type))
    # Datum narození je v Bronze podle zdroje text nebo datum. Nepřevoditelná hodnota dá null.
    if df.schema["person_birthdate"] == pl.String:
        df = df.with_columns(pl.col("person_birthdate").str.slice(0, 10).str.to_date("%Y-%m-%d", strict=False))
    df = df.with_columns(pl.col("person_birthdate").cast(pl.Date, strict=False))

    # DQ nad původními hodnotami, před pseudonymizací (governance, Silver pravidlo 1). V meta.dq_issue a karanténě
    # je identitou řádku pseudonym, ne PERSON_SK: do meta.* patří jen povolené technické klíče (V2 kap. 5.3).
    # Řádek bez person_sk (pk_missing) má pseudonym NULL, proto záložní klíč z _run_id a pořadí řádku.
    key = common.hmac_key(key_vault_url, hmac_secret_name)
    passenger_key = common.pseudonymize("person_sk", "passenger", key, "passenger_key", integer=True)
    row_key = pl.coalesce(passenger_key.cast(pl.String),
                          pl.format("missing:{}:{}", pl.col("_run_id"), pl.col("__row_nr")))
    df = df.with_row_index("__row_nr")
    df, quarantined = common.apply_dq(df, TARGET, run_id, row_key=row_key, source_table=SOURCE_TABLE)
    df = df.drop("__row_nr")  # write_silver odmítá sloupce začínající __

    # Ochrana podle klasifikace
    df = df.with_columns(
        passenger_key,
        common.pseudonymize("document_id", "document", key, "document_key"),
        pl.col("person_birthdate").dt.year().alias("birth_year"),
        # Doplňte odvození městské části z adresy, např. podle bronze.praha_districts.
        pl.lit(None, pl.String).alias("city_district"),
    )
    del key, passenger_key
    df = df.drop([c for c, method in METHODS.items() if method != "keep"])

    # Jeden řádek na klíč (V2 kap. 4.3) a objem dávky. Práh nastavte podle očekávané dávky, tady aspoň 1 řádek.
    df = common.latest_per_key(df, KEY)
    common.check_volume(df, TARGET, run_id, expected_min=1)
    df, _ = common.apply_dq(df, TARGET, run_id, row_key=KEY, source_table=SOURCE_TABLE, expressions=False)

    # Fabric SQL: celá tabulka znovu z Bronze, klíč se před zápisem ověří
    log["rows_written"] = common.write_silver(df, TARGET, keys=KEY, overwrite=True)
    log["status"] = "SUCCESS"
    print(f"{TARGET}: zapsáno {log['rows_written']} z {log['rows_source']} řádků, v karanténě {quarantined}")
except Exception as e:
    log["error_message"] = common.safe_error(e)
    common.print_error(e, TARGET)
    # Nová výjimka jen s bezpečným textem. Samotné raise by text původní chyby vypsalo do výstupu buňky.
    raise RuntimeError(common.safe_error(e)) from None
finally:
    common.log_run(**log)

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }
