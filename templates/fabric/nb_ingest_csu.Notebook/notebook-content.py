# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "jupyter",
# META     "jupyter_kernel_name": "python3.12"
# META   }
# META }

# MARKDOWN ********************

# # nb_ingest_csu
#
# Návštěvnost hromadných ubytovacích zařízení v Praze po měsících (ČSÚ, CSV) do `bronze.csu_accommodation`.
#
# **Kdy:** 1×. Pipeline `pl_bronze_jednorazove`.
#
# **Před prvním spuštěním doplňte `CSU_URL`** (odkaz na CSV z katalogu otevřených dat ČSÚ) a podle souboru oddělovač
# a kódování. S prázdnou adresou se tabulka zapíše do `meta.run_log` jako `FAILED` a nic se nenačte.
#
# Načítá ho `nb_bronze_load` spolu s ostatními zdroji pipeline v jednom běhu (jedna relace, šetření kapacity).
# Jde spustit i samostatně. Logika ingestu je v `nb_common` (`ingest_files`, `ingest_api`), tady je jen zdroj.
#
# Žádné smyčky s čekáním. Po práci zastavte session.

# PARAMETERS CELL ********************

lakehouse = "lh_team_00"  # lakehouse týmu
run_id = ""  # @pipeline().RunId, při ručním spuštění prázdné = nové uuid4
run_date = ""  # datum běhu YYYY-MM-DD v UTC, prázdné = dnes; u snímků je to i _snapshot_date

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

CSU_URL = ""  # doplňte: URL souboru CSV z otevřených dat ČSÚ
CSV_DELIMITER = ","
CSV_ENCODING = "utf-8-sig"


def load_csu(run) -> list:
    return common.ingest_files(run, "csu", CSU_URL, {"": "bronze.csu_accommodation"},
                               encoding=CSV_ENCODING, delimiter=CSV_DELIMITER)

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }

# CELL ********************

# Samostatné spuštění. Když notebook načte nb_bronze_load, buňka nic nedělá (běh řídí nb_bronze_load).
if not globals().get("BRONZE_LOAD"):
    common.use_lakehouse(lakehouse)
    common.finish(load_csu(common.start_run(run_id, run_date)))

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }
