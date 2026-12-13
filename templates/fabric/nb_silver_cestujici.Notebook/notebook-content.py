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
# Vzor Silver notebooku podle `standards/silver.md` a `standards/governance.md`. Čistý Python (polars), společné
# funkce z `nb_common`. Čte jen z Bronze, ke zdroji se nepřipojuje.
#
# 1. Načte `bronze.cestujici`. Tabulka je z Fabric SQL, takže se Silver sestaví celá znovu, bez MERGE a historizace.
#    U tabulek z Azure SQL se čte od watermarku (`get_watermark`) a zapisuje přes MERGE (`write_silver(..., keys=...)`).
#    Bronze tam má po dvou načteních dvě verze téhož klíče. MERGE je sám neodstraní, `write_silver` proto před
#    zápisem nechá jeden řádek na klíč, ten s nejnovějším `_ingested_at`.
# 2. Ověří, že každý sloupec má metodu z klasifikace (`templates/classification_cestujici.yml`). Sloupec bez metody
#    ukončí běh chybou (governance, pravidlo 4).
# 3. Vyčistí text a převede čas ze zóny zdroje (`meta.sources`) do UTC.
# 4. Vyhodnotí DQ pravidla z `meta.dq_rule` nad původními hodnotami, ještě před pseudonymizací.
# 5. Pseudonymizuje a zobecní osobní sloupce podle klasifikace. HMAC klíč čte z Key Vault, nikdy není v parametrech.
# 6. Zapíše `silver.cestujici` a řádek do `meta.run_log`. Při chybě zapíše `FAILED` a skončí chybou, aby selhala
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
    df = common.read_bronze(SOURCE_TABLE)
    log["rows_source"] = df.height
    missing = sorted(set(df.columns) - METHODS.keys())
    if missing:
        raise ValueError(f"Sloupce bez klasifikace: {missing}. Doplňte je do YAML a do METHODS.")

    # Čištění a čas: zóna zdroje z meta.sources, v kódu napevno není
    tz, tz_verified = common.source_timezone(SOURCE)
    text_columns = [c for c, dtype in df.schema.items() if dtype == pl.String and not c.startswith("_")]
    df = df.with_columns([common.clean_text(c) for c in text_columns]).with_columns(common.to_utc("created_at", tz))
    if not tz_verified:
        df = df.with_columns(pl.lit(False).alias("_tz_verified"))

    # DQ nad původními hodnotami, před pseudonymizací (governance, Silver pravidlo 1)
    df, quarantined = common.apply_dq(df, TARGET, run_id, key_columns=["person_sk"])

    # Ochrana podle klasifikace
    key = common.hmac_key(key_vault_url, hmac_secret_name)
    # Datum narození je v Bronze podle zdroje text nebo datum. Nepřevoditelná hodnota dá null.
    birthdate = pl.col("person_birthdate")
    if df.schema["person_birthdate"] == pl.String:
        birthdate = birthdate.str.slice(0, 10).str.to_date("%Y-%m-%d", strict=False)
    df = df.with_columns(
        common.pseudonymize("person_sk", "passenger", key, "passenger_key"),
        common.pseudonymize("document_id", "document", key, "document_key"),
        birthdate.cast(pl.Date, strict=False).dt.year().alias("birth_year"),
        # Doplňte odvození městské části z adresy, např. podle bronze.praha_districts.
        pl.lit(None, pl.String).alias("city_district"),
    )
    del key
    df = df.drop([c for c, method in METHODS.items() if method != "keep"])

    log["rows_written"] = common.write_silver(df, TARGET)  # Fabric SQL: celé znovu z Bronze, bez MERGE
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
