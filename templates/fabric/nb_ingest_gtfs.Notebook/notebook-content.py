# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "jupyter",
# META     "jupyter_kernel_name": "python3.12"
# META   }
# META }

# MARKDOWN ********************

# # nb_ingest_gtfs
#
# Vzor ingestu souboru do Bronze (Bronze standard, kap. 2.2 a 7). Jeden notebook na zdroj, společné funkce z `nb_common`.
#
# - **Zdroj:** PID GTFS (ZIP). Stahuje se **dvakrát**: před 13. 12. a po 13. 12. (změna jízdních řádů).
# - **Výsledek:** `bronze.gtfs_agency`, `bronze.gtfs_routes`, `bronze.gtfs_route_sub_agencies`, `bronze.gtfs_stops`.
#   Ostatní soubory (`stop_times`, `trips`, `calendar`) se nenačítají, ZIP zůstává ve `Files/raw/gtfs/<YYYY-MM-DD>/`.
# - Každý řádek nese `_snapshot_date` = datum stažení. Podle něj Silver pozná novější snímek.
# - Hodnoty CSV se ukládají jako text beze změny, názvy sloupců jen malými písmeny.
# - Za každou tabulku jeden řádek v `meta.run_log`. Když některá tabulka selže, notebook na konci skončí chybou.
#
# Stejný vzor platí pro seznam zastávek PID (`nb_ingest_pid`, také se `_snapshot_date`). Podle Bronze v2 se stahuje
# dvakrát jako GTFS, ze dvou snímků Silver staví SCD2.
# Žádné smyčky s čekáním. Po práci zastavte session.

# CELL ********************

import io
import zipfile

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }

# PARAMETERS CELL ********************

lakehouse = "lh_team_00"  # lakehouse týmu
run_id = ""  # @pipeline().RunId, při ručním spuštění prázdné = nové uuid4
run_date = ""  # datum běhu YYYY-MM-DD v UTC, prázdné = dnes; je to i _snapshot_date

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

SOURCE = "gtfs"
URL = "https://data.pid.cz/PID_GTFS.zip"
MEMBERS = {  # soubor v ZIPu -> cílová tabulka
    "agency.txt": "bronze.gtfs_agency",
    "routes.txt": "bronze.gtfs_routes",
    "route_sub_agencies.txt": "bronze.gtfs_route_sub_agencies",
    "stops.txt": "bronze.gtfs_stops",
}

common.use_lakehouse(lakehouse)
run_id, ingested_at, run_date = common.start_run(run_id, run_date)


def new_log(member: str, target: str) -> dict:
    return {"run_id": run_id, "source_id": f"{SOURCE}.{member.removesuffix('.txt')}", "target_table": target,
            "started_at": ingested_at, "status": "FAILED"}


try:
    content, raw_file_path = common.fetch_raw(URL, SOURCE, run_date)
    archive = zipfile.ZipFile(io.BytesIO(content))
except Exception as e:
    # Bez staženého ZIPu selžou všechny tabulky, do logu jde řádek za každou.
    for member, target in MEMBERS.items():
        common.log_run(**new_log(member, target), error_message=common.safe_error(e))
    common.print_error(e, URL)
    # Nová výjimka jen s bezpečným textem. Samotné raise by text původní chyby vypsalo do výstupu buňky.
    raise RuntimeError(common.safe_error(e)) from None

failed = []
for member, target in MEMBERS.items():
    log = new_log(member, target) | {"raw_file_path": raw_file_path}
    try:
        tbl = common.csv_to_table(archive.read(member))
        log["rows_source"] = tbl.num_rows
        log["rows_written"], log["schema_changed"] = common.write_bronze(
            tbl, target, SOURCE, run_id, ingested_at, snapshot_date=run_date)
        log["status"] = common.count_status(log["rows_source"], log["rows_written"])
    except Exception as e:
        log["error_message"] = common.safe_error(e)
        common.print_error(e, target)
        failed.append(target)
    finally:
        common.log_run(**log)
    print(f"{target}: {log['status']}, zapsáno {log.get('rows_written')} z {log.get('rows_source')} řádků")

if failed:
    raise RuntimeError(f"Selhalo {len(failed)} z {len(MEMBERS)} tabulek, viz meta.run_log (run_id {run_id}).")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }
