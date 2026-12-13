# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "jupyter",
# META     "jupyter_kernel_name": "python3.12"
# META   }
# META }

# MARKDOWN ********************

# # nb_bronze_load
#
# Spouštěcí notebook pro soubory a API: **jeden běh načte všechny zdroje** z parametru `sources` postupně v jedné relaci
# (vyučující kvůli kapacitě nedoporučují spouštět notebook pro každý zdroj zvlášť). Kód zdroje je v `nb_ingest_<zdroj>`,
# logika ingestu v `nb_common`. Všechny zdroje běhu mají stejný `_run_id`, `_ingested_at` a `_snapshot_date`.
#
# | Pipeline | `sources` | Kdy |
# | --- | --- | --- |
# | `pl_bronze_snimky` | `gtfs,pid` | 2× (před a po 13. 12.), oba zdroje tak mají stejný den snímku |
# | `pl_bronze_jednorazove` | `openmeteo,nager,csu,praha` | 1× |
#
# Když některá tabulka selže (`FAILED` v `meta.run_log`), notebook dokončí ostatní zdroje a na konci skončí chybou.
# Opakování je jen ruční, viz README šablon (Ruční opakování ingestu).

# PARAMETERS CELL ********************

lakehouse = "lh_team_00"  # lakehouse týmu
run_id = ""  # @pipeline().RunId, při ručním spuštění prázdné = nové uuid4
run_date = ""  # datum běhu YYYY-MM-DD v UTC, prázdné = dnes; u snímků je to i _snapshot_date
sources = ""  # zdroje oddělené čárkou: gtfs, pid, openmeteo, nager, csu, praha

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }

# CELL ********************

# Parametry se uloží hned: buňky %run níže spustí i buňky parametrů notebooků zdrojů a přepsaly by lakehouse,
# run_id a run_date. BRONZE_LOAD zároveň vypne jejich samostatné spuštění.
BRONZE_LOAD = {"lakehouse": lakehouse, "run_id": run_id, "run_date": run_date, "sources": sources}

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

# MAGIC %run nb_ingest_gtfs

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }

# CELL ********************

# MAGIC %run nb_ingest_pid

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }

# CELL ********************

# MAGIC %run nb_ingest_openmeteo

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }

# CELL ********************

# MAGIC %run nb_ingest_nager

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }

# CELL ********************

# MAGIC %run nb_ingest_csu

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }

# CELL ********************

# MAGIC %run nb_ingest_praha

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }

# CELL ********************

common = globals()["common"]  # funkce z nb_common (%run výše), přes globals() kvůli lintu (ruff F821)

SOURCES = ["gtfs", "pid", "openmeteo", "nager", "csu", "praha"]
LOADERS = {code: globals()[f"load_{code}"] for code in SOURCES}  # funkce load_<zdroj> z notebooků nb_ingest_<zdroj>

codes = [c.strip() for c in BRONZE_LOAD["sources"].split(",") if c.strip()]
unknown = [c for c in codes if c not in LOADERS]
if not codes or unknown:
    raise ValueError(f"Parametr sources: zadejte zdroje z {', '.join(SOURCES)} (neznámé: {unknown}).")

common.use_lakehouse(BRONZE_LOAD["lakehouse"])
run = common.start_run(BRONZE_LOAD["run_id"], BRONZE_LOAD["run_date"])
print(f"run_id: {run[0]}")
statuses = []
for code in codes:
    print(f"--- {code}")
    statuses += LOADERS[code](run)
common.finish(statuses)

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }
