# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "jupyter",
# META     "jupyter_kernel_name": "python3.12"
# META   }
# META }

# MARKDOWN ********************

# # nb_ingest_openmeteo
#
# Vzor ingestu z API do Bronze (Bronze standard, kap. 7). Jeden notebook na zdroj, společné funkce z `nb_common`.
#
# - **Zdroj:** Open-Meteo, hodinový archiv počasí pro Prahu za 1. 1. – 1. 8. 2026. Načítá se **jednou**.
# - **Výsledek:** `bronze.openmeteo_hourly`, jeden řádek na hodinu. Surová odpověď v `Files/raw/openmeteo/<YYYY-MM-DD>/`.
# - Parametr `timezone` se v URL vynechává, data pak přijdou v UTC.
# - Pole z `hourly` se rozbalí do sloupců (jednoduchá pole Bronze kap. 5 povoluje), názvy jen malými písmeny.
# - Zápis jen přidáním. Každé spuštění řádky přidá znovu, proto se notebook spouští jen jednou.
#   Při selhání smažte řádky běhu podle `_run_id` a spusťte ho ručně znovu (viz `templates/README.md`).
#
# Žádné smyčky s čekáním. Po práci zastavte session.

# CELL ********************

import json

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }

# PARAMETERS CELL ********************

lakehouse = "lh_team_00"  # lakehouse týmu
run_id = ""  # @pipeline().RunId, při ručním spuštění prázdné = nové uuid4
run_date = ""  # datum běhu YYYY-MM-DD v UTC, prázdné = dnes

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

SOURCE = "openmeteo"
TARGET = "bronze.openmeteo_hourly"
HOURLY = [
    "temperature_2m", "apparent_temperature", "precipitation", "rain", "snowfall",
    "snow_depth", "weather_code", "wind_speed_10m", "is_day",
]
URL = (
    "https://archive-api.open-meteo.com/v1/archive?latitude=50.088&longitude=14.4208"
    f"&start_date=2026-01-01&end_date=2026-08-01&hourly={','.join(HOURLY)}"
)

common.use_lakehouse(lakehouse)
run_id, ingested_at, run_date = common.start_run(run_id, run_date)

log = {"run_id": run_id, "source_id": f"{SOURCE}.hourly", "target_table": TARGET,
       "started_at": ingested_at, "status": "FAILED"}
try:
    content, log["raw_file_path"] = common.fetch_raw(URL, SOURCE, run_date, filename="archive.json")
    rows = common.columns_to_rows(json.loads(content)["hourly"])
    log["rows_source"] = len(rows)
    log["rows_written"], log["schema_changed"] = common.write_bronze(
        common.json_to_table(rows), TARGET, SOURCE, run_id, ingested_at)
    log["status"] = common.count_status(log["rows_source"], log["rows_written"])
except Exception as e:
    log["error_message"] = common.safe_error(e)
    common.print_error(e, TARGET)
    # Nová výjimka jen s bezpečným textem. Samotné raise by text původní chyby vypsalo do výstupu buňky.
    raise RuntimeError(common.safe_error(e)) from None
finally:
    common.log_run(**log)

print(f"{TARGET}: {log['status']}, zapsáno {log['rows_written']} z {log['rows_source']} řádků, run_id {run_id}")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }
