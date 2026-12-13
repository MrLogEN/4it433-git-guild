# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "jupyter",
# META     "jupyter_kernel_name": "python3.12"
# META   }
# META }

# MARKDOWN ********************

# # nb_ingest_fabric_sql
#
# Fabric SQL `SQL_4IT433` (schéma `dbo`, 9 tabulek) notebookem do `bronze.<tabulka malými>`. Alternativa ke Copy jobu.
# **Načítá se jen jednou**, po ověřeném načtení už ke zdroji nepřistupovat. Tým, který má data načtená v jiném tvaru,
# je převede přes `nb_bronze_migrace` (Bronze kap. 2.3).
#
# **Před spuštěním doplňte** `sql_server` a `sql_database` z nastavení SQL databáze ve Fabricu a v `source_tables`
# vyjmenujte tabulky (CESTUJICI, REVIZOR, PREPRAVNI_KONTROLA, POHLEDAVKA, PLATBA, COLLECTION_VYMAHANI,
# CLAIM_REKLAMACE_POKUTY, REFUND, PODNET_CESTUJICIHO). Výchozí hodnoty jsou prázdné, aby se zdroj nenačetl omylem.
#
# Logika je v `nb_common` (`ingest_sql`). Žádné smyčky s čekáním. Po práci zastavte session.

# PARAMETERS CELL ********************

lakehouse = "lh_team_00"  # lakehouse týmu
run_id = ""  # @pipeline().RunId, při ručním spuštění prázdné = nové uuid4
run_date = ""  # datum běhu YYYY-MM-DD v UTC, prázdné = dnes; u snímků je to i _snapshot_date
sql_server = ""  # doplňte: server SQL databáze SQL_4IT433 ve Fabricu
sql_database = ""  # doplňte: název databáze
sql_schema = "dbo"
source_tables = ""  # tabulky oddělené čárkou, viz popis výše
time_column = ""  # u Fabric SQL se nepoužívá, načítá se celé
time_from = ""
time_to = ""
time_check = "false"
sql_where = ""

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

tables = [t.strip() for t in source_tables.split(",") if t.strip()]
if not tables:
    raise ValueError("Chybí parametr source_tables.")

if time_check.strip().lower() == "true":  # jen kontrola času ve zdroji, nic se nezapisuje
    if not time_column:
        raise ValueError("Pro kontrolu vyplňte time_column.")
    conn = common.sql_connection(sql_server, sql_database)
    for table in tables:
        c = common.check_time_column(conn, sql_schema, table, time_column)
        print(f"{table}.{time_column}: řádků {c['rows']}, bez času {c['null']}, jiný formát {c['bad_format']}, "
              f"rozsah {c['min']} až {c['max']}")
        if c["null"] or c["bad_format"]:
            print(f"  Pozor: {c['null'] + c['bad_format']} řádků se po částech nenačte, načtěte je zvlášť "
                  f"(sql_where: TRY_CONVERT(datetime2, [{time_column}]) IS NULL, prázdné time_column).")
else:
    common.use_lakehouse(lakehouse)
    run = common.start_run(run_id, run_date)
    print(f"run_id: {run[0]}")
    common.finish(common.ingest_sql(run, "fabric_sql", sql_server, sql_database, sql_schema, tables, sql_where,
                                    time_column, time_from, time_to))

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }
