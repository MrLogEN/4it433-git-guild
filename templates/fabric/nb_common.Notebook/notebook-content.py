# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "jupyter",
# META     "jupyter_kernel_name": "python3.12"
# META   }
# META }

# MARKDOWN ********************

# # nb_common
#
# Sdílené funkce pro Bronze a Silver. Čistý Python bez Sparku. Notebook se nespouští sám, volající notebook
# ho vloží příkazem `%run nb_common` v samostatné buňce hned za buňkou parametrů a pak si funkce převezme:
#
# ```python
# common = globals()["common"]  # funkce z nb_common, přes globals() kvůli lintu (ruff F821)
# common.use_lakehouse(lakehouse)
# ```
#
# Buňka s `%run nb_common` smí obsahovat jen tento jeden řádek: žádný další kód, komentář ani jiný magic příkaz.
# Jinak Fabric skončí chybou `MagicUsageError: %run cannot run with other code or magic commands`.
# Řádek `common = globals()["common"]` proto patří až do další buňky.
#
# | Část | Funkce |
# | --- | --- |
# | Společné | `use_lakehouse`, `start_run`, `log_run`, `count_status`, `safe_error`, `print_error` |
# | Bronze | `fetch_raw`, `save_file`, `write_bronze`, `csv_to_table`, `json_to_table`, `columns_to_rows`, `count_run_rows`, `run_max` |
# | Bronze ingest | `ingest_files` (CSV, ZIP s CSV), `ingest_api` (JSON, GeoJSON), `ingest_sql` (Fabric SQL, Azure SQL po dávkách), `ingest_table`, `finish` |
# | Bronze SQL | `sql_connection`, `read_sql`, `time_filter`, `check_time_column` |
# | Silver | `read_bronze`, `source_timezone`, `to_utc`, `clean_text`, `to_bool`, `hmac_key`, `pseudonymize`, `apply_dq`, `latest_per_key`, `write_silver`, `get_watermark`, `set_watermark` |
#
# Text výjimky se nikam nezapisuje ani nevypisuje, může obsahovat osobní údaj nebo token. Do `meta.run_log` jde jen
# výstup `safe_error()`: typ chyby, u HTTP stavový kód, u databáze SQLSTATE a funkce, kde chyba vznikla.
# `print_error()` vypíše do výstupu buňky totéž a řádky tracebacku bez textu výjimky. Notebook pak chybu vyhodí
# jako `raise RuntimeError(common.safe_error(e)) from None`, aby původní text nevypsal ani Fabric.

# CELL ********************

import csv
import hashlib
import hmac
import io
import json
import re
import traceback
import unicodedata
import struct
import uuid
import zipfile
from datetime import date, datetime, time, timezone
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from urllib.parse import unquote, urlsplit

import polars as pl
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.dataset as ds
import requests
from deltalake import DeltaTable, write_deltalake
from deltalake.exceptions import TableNotFoundError

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }

# MARKDOWN ********************

# ## Společné: lakehouse, běh, log a chyby

# CELL ********************

SCHEMAS = {"bronze", "silver", "meta"}
_lakehouse_path = ""


def use_lakehouse(name: str) -> None:
    """Nastaví lakehouse, do kterého se čte a zapisuje. Volá se jednou hned po %run nb_common."""
    global _lakehouse_path
    _lakehouse_path = notebookutils.lakehouse.getWithProperties(name)["properties"]["abfsPath"]


def lakehouse_path() -> str:
    if not _lakehouse_path:
        raise RuntimeError("Nejdřív zavolejte use_lakehouse(lakehouse).")
    return _lakehouse_path


def storage_options() -> dict:
    """Token pro OneLake. Získává se při každém volání, aby dlouhý běh nepoužil prošlý token."""
    return {"bearer_token": notebookutils.credentials.getToken("storage"), "use_fabric_endpoint": "true"}


def table_uri(table: str) -> str:
    """'bronze.gtfs_routes' -> abfss://.../Tables/bronze/gtfs_routes. Jiná schémata než bronze, silver, meta odmítne."""
    schema, _, name = table.partition(".")
    if schema not in SCHEMAS or not re.fullmatch(r"[a-z0-9_]+", name):
        raise ValueError(f"Neplatný název tabulky {table!r}, čekám bronze|silver|meta.<název>.")
    return f"{lakehouse_path()}/Tables/{schema}/{name}"


def open_table(table: str) -> DeltaTable | None:
    """Delta tabulka, nebo None, když ještě neexistuje."""
    try:
        return DeltaTable(table_uri(table), storage_options=storage_options())
    except TableNotFoundError:
        return None


def column_names(table: str) -> list[str]:
    dt = open_table(table)
    return [] if dt is None else [field.name for field in dt.schema().fields]


def append_table(table: str, data: pa.Table) -> None:
    """Jen přidání řádků. Nový sloupec se do tabulky přidá (schema_mode merge)."""
    write_deltalake(table_uri(table), data, mode="append", schema_mode="merge", storage_options=storage_options())


def start_run(run_id: str = "", run_date: str = "") -> tuple[str, datetime, date]:
    """Vrátí (run_id, začátek běhu v UTC, datum běhu).

    run_id přichází z pipeline (@pipeline().RunId), při ručním spuštění je prázdné a vznikne nové uuid4.
    Začátek běhu je _ingested_at pro všechny tabulky běhu (Bronze kap. 4).
    """
    started_at = datetime.now(timezone.utc)
    return run_id or str(uuid.uuid4()), started_at, date.fromisoformat(run_date) if run_date else started_at.date()


# meta.run_log podle Bronze standardu, kap. 6. Jeden řádek na cílovou tabulku a běh, stejně pro Bronze i Silver.
RUN_LOG_SCHEMA = pa.schema([
    ("run_id", pa.string()),
    ("source_id", pa.string()),
    ("target_table", pa.string()),
    ("started_at", pa.timestamp("us", tz="UTC")),
    ("finished_at", pa.timestamp("us", tz="UTC")),
    ("status", pa.string()),
    ("rows_source", pa.int64()),
    ("rows_written", pa.int64()),
    ("schema_changed", pa.bool_()),
    ("raw_file_path", pa.string()),
    ("watermark_to", pa.string()),
    ("error_message", pa.string()),
])
RUN_STATUSES = {"SUCCESS", "WARNING", "FAILED"}


def count_status(rows_source: int, rows_written: int) -> str:
    """SUCCESS, když počty sedí, jinak WARNING (Bronze kap. 6)."""
    return "SUCCESS" if rows_source == rows_written else "WARNING"


def log_run(run_id: str, source_id: str, target_table: str, started_at: datetime, status: str,
            rows_source: int | None = None, rows_written: int | None = None, schema_changed: bool | None = None,
            raw_file_path: str | None = None, watermark_to: str | None = None,
            error_message: str | None = None, finished_at: datetime | None = None) -> None:
    """Zapíše jeden řádek do meta.run_log. Volá se ve finally, aby se zapsal i neúspěšný běh.

    error_message je jen výstup safe_error(), nikdy text výjimky.
    """
    if status not in RUN_STATUSES:
        raise ValueError(f"Neznámý stav {status!r}, povolené jsou {sorted(RUN_STATUSES)}.")
    row = {
        "run_id": run_id,
        "source_id": source_id,
        "target_table": target_table,
        "started_at": started_at,
        "finished_at": finished_at or datetime.now(timezone.utc),
        "status": status,
        "rows_source": rows_source,
        "rows_written": rows_written,
        "schema_changed": schema_changed,
        "raw_file_path": raw_file_path,
        "watermark_to": watermark_to,
        "error_message": error_message,
    }
    append_table("meta.run_log", pa.Table.from_pylist([row], schema=RUN_LOG_SCHEMA))


def safe_error(e: BaseException) -> str:
    """Text chyby pro meta.run_log: typ chyby, bezpečný kód a funkce, kde chyba vznikla.

    Text výjimky se nezapisuje nikdy. Zpráva z HTTP klienta může obsahovat URL s tokenem,
    zpráva z ovladače databáze nebo z převodu typů hodnotu z řádku, tedy i osobní údaj.
    """
    parts = [type(e).__name__]
    status = getattr(getattr(e, "response", None), "status_code", None)
    if isinstance(status, int):
        parts.append(f"http_status={status}")
    sqlstate = e.args[0] if e.args else None  # pyodbc dává SQLSTATE jako první argument
    if type(e).__module__ == "pyodbc" and isinstance(sqlstate, str) and re.fullmatch(r"[0-9A-Z]{5}", sqlstate):
        parts.append(f"sqlstate={sqlstate}")
    tb = e.__traceback__
    while tb is not None and tb.tb_next is not None:
        tb = tb.tb_next
    if tb is not None:
        parts.append(f"v {tb.tb_frame.f_code.co_name}")
    return " ".join(parts)


def print_error(e: BaseException, target: str) -> None:
    """Vypíše do výstupu buňky, kde chyba vznikla: safe_error(e) a řádky tracebacku. Text výjimky nevypisuje.

    Zpráva výjimky může citovat hodnotu z řádku (osobní údaj) nebo URL s tokenem a do výstupu buňky nepatří
    (governance kap. 2, pravidlo 8). U zřetězené výjimky se stejně vypíše i její příčina.
    Notebook pak chybu vyhazuje jako RuntimeError(safe_error(e)) from None, aby text nevypsal ani Fabric.
    """
    print(f"CHYBA při zpracování {target}:")
    seen = set()
    while e is not None and id(e) not in seen:
        seen.add(id(e))
        print(f"{safe_error(e)}\n{''.join(traceback.format_tb(e.__traceback__))}", end="")
        e = e.__cause__ or e.__context__
        if e is not None:
            print("Příčina:")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }

# MARKDOWN ********************

# ## Bronze: surové soubory a zápis
#
# Bronze data neopravuje ani nepřevádí (Bronze kap. 1 a 5). Názvy sloupců jen malými písmeny, znaky, které Delta
# nepovolí, se nahradí podtržítkem. Vnořené objekty JSON zůstávají jako struktura. Zápis je jen append.

# CELL ********************

DELTA_FORBIDDEN = re.compile(r"[ ,;{}()\n\t=]")


def save_file(content: bytes, relative_path: str) -> bool:
    """Uloží soubor do lakehouse (např. Files/raw/...). Existující soubor nepřepíše.

    Soubor se nahraje pod dočasným názvem a pak přesune, aby na cílové cestě nikdy nebyl napůl zapsaný.
    Vrátí True, když soubor zapsal, False, když už existoval.
    """
    fs = notebookutils.fs
    path = f"{lakehouse_path()}/{relative_path}"
    if fs.exists(path):
        return False
    folder = path.rsplit("/", 1)[0]
    fs.mkdirs(folder)
    staged = f"{folder}/.tmp-{uuid.uuid4().hex}"
    with TemporaryDirectory() as temp_dir:
        local = Path(temp_dir) / "file"
        local.write_bytes(content)
        try:
            if not fs.cp(local.as_uri(), staged):
                raise OSError("Soubor se nepodařilo nahrát do OneLake.")
            if fs.mv(staged, path, False, False):
                return True
        finally:
            if fs.exists(staged):
                fs.rm(staged)
    if not fs.exists(path):
        raise OSError("Soubor se nepodařilo uložit na cílovou cestu.")
    return False


def read_file(relative_path: str) -> bytes:
    with TemporaryDirectory() as temp_dir:
        local = Path(temp_dir) / "file"
        if not notebookutils.fs.cp(f"{lakehouse_path()}/{relative_path}", local.as_uri()):
            raise OSError("Soubor se nepodařilo načíst z OneLake.")
        return local.read_bytes()


def download(url: str, headers: dict | None = None, secrets: dict | None = None, key_vault_url: str = "") -> bytes:
    """Stáhne URL. headers = veřejné hlavičky, secrets = {hlavička: název tajemství v Key Vault}.

    Tajné hlavičky se posílají jen přes HTTPS a bez přesměrování, aby neodešly na jinou adresu.
    """
    headers = dict(headers or {})
    if secrets:
        if urlsplit(url).scheme != "https" or urlsplit(key_vault_url).scheme != "https":
            raise ValueError("Tajné hlavičky jen přes HTTPS a s HTTPS adresou Key Vault v key_vault_url.")
        for name, secret_name in secrets.items():
            headers[name] = notebookutils.credentials.getSecret(key_vault_url, secret_name)
    response = requests.get(url, headers=headers, timeout=300, allow_redirects=not secrets)
    if secrets and response.is_redirect:
        raise ValueError("S tajnou hlavičkou použijte cílové URL bez přesměrování.")
    response.raise_for_status()
    return response.content


def fetch_raw(url: str, source: str, run_date: date, filename: str = "", **download_options) -> tuple[bytes, str]:
    """Surový soubor nebo odpověď API pro daný den. Vrátí (obsah, cesta pro raw_file_path).

    Ukládá se beze změny do Files/raw/<zdroj>/<YYYY-MM-DD>/<původní_název> (Bronze kap. 3).
    Když soubor pro daný den už existuje, znovu se nestahuje (Bronze kap. 7).
    """
    filename = filename or unquote(urlsplit(url).path.rstrip("/").rsplit("/", 1)[-1])
    if not filename or filename in {".", ".."} or "/" in filename or "\\" in filename:
        raise ValueError("Z URL nejde určit název souboru, zadejte filename.")
    relative_path = f"Files/raw/{source}/{run_date.isoformat()}/{filename}"
    if notebookutils.fs.exists(f"{lakehouse_path()}/{relative_path}"):
        return read_file(relative_path), relative_path
    content = download(url, **download_options)
    if not save_file(content, relative_path):  # mezitím ho uložil jiný běh
        content = read_file(relative_path)
    return content, relative_path


def csv_to_table(content: bytes, encoding: str = "utf-8-sig", delimiter: str = ",") -> pa.Table:
    """CSV beze změny hodnot: všechny sloupce jako text, prázdná hodnota zůstává prázdným textem."""
    reader = csv.reader(io.StringIO(content.decode(encoding), newline=""), delimiter=delimiter)
    header = next(reader)
    rows = [row for row in reader if row]
    if any(len(row) != len(header) for row in rows):
        raise ValueError("Řádek CSV má jiný počet hodnot než hlavička.")
    arrays = [pa.array([row[i] for row in rows], pa.string()) for i in range(len(header))]
    return pa.Table.from_arrays(arrays, names=header)


def json_to_table(records: list[dict]) -> pa.Table:
    """Záznamy JSON tak, jak přišly: vnořené objekty jako struktura, seznamy jako seznam (Bronze kap. 5).

    Sloupec, který má v různých záznamech různé typy, se uloží jako text JSON, aby se hodnota neztratila.
    """
    names = list(dict.fromkeys(key for record in records for key in record))
    arrays = []
    for name in names:
        values = [record.get(name) for record in records]
        try:
            arrays.append(pa.array(values))
        except (pa.ArrowInvalid, pa.ArrowTypeError):
            arrays.append(pa.array([None if v is None else json.dumps(v, ensure_ascii=False) for v in values]))
    return pa.Table.from_arrays(arrays, names=names)


def columns_to_rows(columns: dict[str, list]) -> list[dict]:
    """Objekt jednoduchých polí stejné délky (např. hourly z Open-Meteo) na řádky. Bronze kap. 5 to povoluje."""
    names = list(columns)
    return [dict(zip(names, values, strict=True)) for values in zip(*columns.values(), strict=True)]


def bronze_columns(names: list[str]) -> list[str]:
    """Názvy sloupců ze zdroje jen malými písmeny (Bronze kap. 3).

    Znaky, které Delta nepovolí (mezera, čárka, závorka...), se nahradí podtržítkem. Tým to uvede v README.
    """
    result = [DELTA_FORBIDDEN.sub("_", str(name).strip().lower()) for name in names]
    duplicates = sorted({name for name in result if result.count(name) > 1})
    if duplicates:
        raise ValueError(f"Po převodu na malá písmena se opakují sloupce {duplicates}.")
    return result


def _null_columns_as_text(tbl: pa.Table) -> pa.Table:
    """Sloupec, který je v celém načtení prázdný, nemá typ. Delta ho neumí uložit, proto se uloží jako text."""
    for i, field in enumerate(tbl.schema):
        if pa.types.is_null(field.type):
            tbl = tbl.set_column(i, field.name, tbl.column(i).cast(pa.string()))
    return tbl


def count_run_rows(table: str, run_id: str) -> int:
    """Počet řádků tabulky s daným _run_id (rows_written podle Bronze kap. 6)."""
    dt = open_table(table)
    return 0 if dt is None else dt.to_pyarrow_dataset().count_rows(filter=ds.field("_run_id") == run_id)


def find_column(table: str, column: str) -> str:
    """Skutečný název sloupce v tabulce bez ohledu na velikost písmen. Copy job ukládá názvy velkými písmeny."""
    names = column_names(table)
    if column in names:
        return column
    matches = [name for name in names if name.lower() == column.lower()]
    if len(matches) != 1:
        raise KeyError(f"Tabulka {table} nemá právě jeden sloupec {column}.")
    return matches[0]


def run_max(table: str, run_id: str, column: str) -> str | None:
    """Nejvyšší hodnota sloupce v řádcích s daným _run_id, jako text (watermark_to, Bronze kap. 2.1).

    Sloupec se hledá bez ohledu na velikost písmen. Když v tabulce není, skončí chybou KeyError.
    """
    dt = open_table(table)
    if dt is None:
        return None
    column = find_column(table, column)
    values = dt.to_pyarrow_dataset().to_table(columns=[column], filter=ds.field("_run_id") == run_id).column(0)
    if pa.types.is_string(values.type) or pa.types.is_large_string(values.type):
        parsed = _max_time_text(values)  # čas uložený ve zdroji jako text: maximum jako datum, ne jako řetězec
        if parsed is not None:
            return parsed.isoformat(sep=" ")
    top = pc.max(values).as_py()
    if isinstance(top, datetime):
        top = top.replace(tzinfo=None).isoformat(sep=" ")  # čas zdroje beze změny, bez štítku UTC z Delta
    return None if top is None else str(top)


def _max_time_text(values) -> datetime | None:
    """Nejvyšší čas z textových hodnot ve formátu ISO (2026-01-15 17:00, 2026-01-15T17:00:00).
    Hodnoty v jiném formátu se přeskočí. None, když žádná hodnota není čas."""
    top = None
    for value in pc.unique(values).to_pylist():
        try:
            parsed = datetime.fromisoformat(value).replace(tzinfo=None) if value else None
        except ValueError:
            continue
        if parsed is not None and (top is None or parsed > top):
            top = parsed
    return top


def write_bronze(df, target_table: str, source: str, run_id: str, ingested_at: datetime,
                 snapshot_date: date | None = None) -> tuple[int, bool]:
    """Přidá technické sloupce a zapíše řádky do Bronze jen přidáním (append).

    df je pyarrow Table nebo polars DataFrame. snapshot_date jen u GTFS a seznamu zastávek PID (Bronze kap. 4).
    Vrátí (rows_written, schema_changed): počet řádků v Bronze s tímto _run_id a jestli zdroj přinesl nový sloupec.
    """
    if not target_table.startswith("bronze."):
        raise ValueError("write_bronze zapisuje jen do schématu bronze.")
    tbl = df.to_arrow() if hasattr(df, "to_arrow") else df
    tbl = _null_columns_as_text(tbl.rename_columns(bronze_columns(tbl.column_names)))
    n = tbl.num_rows
    tbl = tbl.append_column("_source", pa.array([source] * n, pa.string()))
    # Text ISO 8601 v UTC, stejně jako audit sloupec Copy jobu (Bronze kap. 4).
    ingested_text = ingested_at.astimezone(timezone.utc).isoformat()
    tbl = tbl.append_column("_ingested_at", pa.array([ingested_text] * n, pa.string()))
    tbl = tbl.append_column("_run_id", pa.array([run_id] * n, pa.string()))
    if snapshot_date is not None:
        tbl = tbl.append_column("_snapshot_date", pa.array([snapshot_date] * n, pa.date32()))

    existing = open_table(target_table)
    schema_changed = False
    if existing is not None:
        fields = {field.name: str(field.type).lower() for field in existing.schema().fields}
        if "timestamp" in fields.get("_ingested_at", ""):
            raise ValueError("Sloupec _ingested_at je v tabulce timestamp. Před appendem ho převeďte na text ISO 8601.")
        schema_changed = bool(set(tbl.column_names) - fields.keys())
    append_table(target_table, tbl)
    return count_run_rows(target_table, run_id), schema_changed

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }

# MARKDOWN ********************

# ## Bronze: ingest podle typu zdroje
#
# Jedno volání načte celý zdroj: stáhne nebo přečte data, zapíše je přes `write_bronze` a za každou cílovou tabulku
# zapíše řádek do `meta.run_log` (i při chybě). Notebook zdroje `nb_ingest_<zdroj>` pak obsahuje jen URL a nastavení.
# `run` je výsledek `start_run()`: `(run_id, začátek běhu, datum běhu)`. Funkce vrací seznam stavů tabulek,
# `finish(stavy)` skončí chybou, když některá tabulka selhala.

# CELL ********************

def ingest_table(read, source: str, source_object: str, target_table: str, run: tuple,
                 snapshot: bool = False, watermark_column: str = "") -> str:
    """Načte jednu cílovou tabulku. read() vrací (pyarrow Table, raw_file_path nebo None).
    Zapíše řádek do meta.run_log, při úspěchu i při chybě. Vrátí SUCCESS, WARNING nebo FAILED."""
    run_id, ingested_at, run_date = run
    log = {"run_id": run_id, "source_id": f"{source}.{source_object}", "target_table": target_table,
           "started_at": datetime.now(timezone.utc), "status": "FAILED"}
    try:
        tbl, log["raw_file_path"] = read()
        log["rows_source"] = tbl.num_rows
        log["rows_written"], log["schema_changed"] = write_bronze(
            tbl, target_table, source, run_id, ingested_at, snapshot_date=run_date if snapshot else None)
        log["status"] = count_status(log["rows_source"], log["rows_written"])
        if watermark_column:
            try:
                log["watermark_to"] = run_max(target_table, run_id, watermark_column)
            except Exception as e:  # data jsou zapsaná: ne FAILED (opakování by je zdvojilo), jen WARNING
                log["status"], log["error_message"] = "WARNING", safe_error(e)
                print_error(e, f"{target_table} (watermark_to)")
    except Exception as e:
        log["error_message"] = safe_error(e)
        print_error(e, target_table)
    finally:
        log_run(**log)
    print(f"{log['status']:7} | {target_table:35} | zdroj: {log.get('rows_source')} | zapsáno: {log.get('rows_written')}")
    return log["status"]


def finish(statuses: list) -> None:
    """Skončí chybou, když některá tabulka selhala, aby ji pipeline označila jako Failed."""
    if not statuses:
        raise ValueError("Nic k načtení: vyplňte zdroje nebo tabulky.")
    failed = statuses.count("FAILED")
    if failed:
        raise RuntimeError(f"Selhalo {failed} z {len(statuses)} tabulek, viz meta.run_log.")


def _text_if_null_type(tbl: pa.Table) -> pa.Table:
    """Sloupec, jehož struktura obsahuje typ null (pole, které je ve všech záznamech prázdné), Delta neuloží.
    Takový sloupec se uloží jako text JSON, hodnoty zůstanou beze změny."""
    for i, field in enumerate(tbl.schema):
        if "null" in str(field.type) and not pa.types.is_null(field.type):
            values = [None if v is None else json.dumps(v, ensure_ascii=False, default=str)
                      for v in tbl.column(i).to_pylist()]
            tbl = tbl.set_column(i, field.name, pa.array(values, pa.string()))
    return tbl


def ingest_files(run: tuple, source: str, url: str, members: dict, snapshot: bool = False,
                 encoding: str = "utf-8-sig", delimiter: str = ",", **download_options) -> list:
    """CSV nebo ZIP s CSV. members = {soubor ve ZIPu: cílová tabulka}, u samotného CSV {"": cílová tabulka}.
    Soubor se stáhne jednou do Files/raw/<zdroj>/<YYYY-MM-DD>/."""
    statuses, cache = [], {}

    def raw() -> tuple:
        if "raw" not in cache:
            if not url:
                raise ValueError(f"Chybí URL pro {source}, doplňte ji v notebooku zdroje.")
            cache["raw"] = fetch_raw(url, source, run[2], **download_options)
        return cache["raw"]

    for member, target in members.items():
        def read(m: str = member) -> tuple:
            content, path = raw()
            if m:
                with zipfile.ZipFile(io.BytesIO(content)) as archive:
                    content = archive.read(m)
            return csv_to_table(content, encoding, delimiter), path

        name = member.rsplit(".", 1)[0] if member else target.split(".", 1)[1].removeprefix(f"{source}_")
        statuses.append(ingest_table(read, source, name, target, run, snapshot))
    return statuses


def ingest_api(run: tuple, source: str, target_table: str, urls: dict, json_path: str = "",
               snapshot: bool = False, **download_options) -> list:
    """JSON nebo GeoJSON z jedné či víc URL do jedné tabulky. urls = {URL: název raw souboru}, aby se dvě
    odpovědi se stejným koncem URL (Nager.Date 2026 a 2027) nepřepsaly. json_path = klíče k záznamům
    oddělené tečkou (stopGroups, features, hourly). Sloupcový tvar (Open-Meteo hourly) se převede na řádky."""
    def read() -> tuple:
        if not urls or not all(urls):
            raise ValueError(f"Chybí URL pro {target_table}, doplňte ji v notebooku zdroje.")
        records, paths = [], []
        for url, filename in urls.items():
            content, path = fetch_raw(url, source, run[2], filename=filename, **download_options)
            data = json.loads(content)
            for key in [k for k in json_path.split(".") if k]:
                data = data[key]
            if isinstance(data, dict) and data and all(isinstance(v, list) for v in data.values()):
                data = columns_to_rows(data)
            records += [data] if isinstance(data, dict) else data
            paths.append(path)
        return _text_if_null_type(json_to_table(records)), " ".join(paths)

    name = target_table.split(".", 1)[1].removeprefix(f"{source}_")
    return [ingest_table(read, source, name, target_table, run, snapshot)]


# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }

# MARKDOWN ********************

# ## Bronze: SQL zdroje notebookem
#
# Standard Bronze (kap. 2) nechává volbu na týmu: Copy job (log přes `nb_bronze_run_log`) nebo notebook.
# Notebook čte po dávkách přes `pyodbc` s tokenem Entra, žádné heslo v kódu. Velké tabulky po částech podle času
# (`time_filter`). Čas se ve zdroji převádí přes `TRY_CONVERT(datetime2, …)`, protože v Azure SQL bývá uložený
# jako text (`nvarchar`) a obyčejné porovnání by porovnávalo řetězce.

# CELL ********************

SQL_TYPES = {int: pa.int64(), float: pa.float64(), str: pa.string(), bool: pa.bool_(), bytes: pa.binary(),
             date: pa.date32()}


def sql_connection(server: str, database: str):
    """Přihlášení tokenem přihlášeného uživatele nebo identity pipeline, žádné heslo v kódu."""
    import pyodbc

    if not (server and database):
        raise ValueError("Chybí parametr sql_server nebo sql_database.")
    token = notebookutils.credentials.getToken("https://database.windows.net/").encode("utf-16-le")
    token_struct = struct.pack(f"<I{len(token)}s", len(token), token)
    return pyodbc.connect(
        f"Driver={{ODBC Driver 18 for SQL Server}};Server={server},1433;Database={database};"
        "Encrypt=yes;TrustServerCertificate=no;",
        attrs_before={1256: token_struct},  # 1256 = SQL_COPT_SS_ACCESS_TOKEN
    )


def _sql_column(values: list, description: tuple) -> pa.Array:
    """Typ podle sloupce ve zdroji, stejný pro všechny dávky."""
    py_type, precision, scale = description[1], description[4], description[5]
    try:
        if py_type is time:  # Delta nemá typ TIME
            return pa.array([None if v is None else v.isoformat() for v in values], pa.string())
        if py_type is datetime:  # čas beze změny (Bronze kap. 4), SQL endpoint neumí timestamp bez zóny
            return pa.array(values, pa.timestamp("us", tz="UTC"))
        if py_type is Decimal and precision and precision <= 38:
            return pa.array(values, pa.decimal128(precision, scale or 0))
        if py_type in SQL_TYPES:
            return pa.array(values, SQL_TYPES[py_type])
    except (pa.ArrowInvalid, pa.ArrowTypeError, OverflowError):
        pass
    return pa.array([None if v is None else str(v) for v in values], pa.string())


def _sql_name(name: str) -> str:
    if not re.fullmatch(r"\w+", name or ""):
        raise ValueError(f"Neplatný název {name!r}.")
    return f"[{name}]"


def read_sql(conn, schema: str, table: str, where: str = "", batch_size: int = 100_000) -> pa.Table:
    """Jedna tabulka ze zdroje po dávkách, aby se nedržela v paměti jako objekty Pythonu."""
    query = f"SELECT * FROM {_sql_name(schema)}.{_sql_name(table)}" + (f" WHERE {where}" if where else "")
    cursor = conn.cursor()
    cursor.execute(query)
    desc = cursor.description
    parts = []
    while rows := cursor.fetchmany(batch_size):
        columns = list(zip(*rows, strict=True))
        parts.append(pa.table({d[0]: _sql_column(list(c), d) for d, c in zip(desc, columns, strict=True)}))
    if not parts:
        return pa.table({d[0]: _sql_column([], d) for d in desc})
    return pa.concat_tables(parts)


def time_filter(column: str, start: str = "", end: str = "") -> str:
    """Podmínka pro část tabulky: start <= čas < end (prázdný end = bez horní hranice), přes TRY_CONVERT,
    takže funguje i pro čas uložený jako text. start a end ve formátu RRRR-MM-DD nebo RRRR-MM-DD HH:MM."""
    if not column:
        return ""
    col = f"TRY_CONVERT(datetime2, {_sql_name(column)})"
    parts = []
    for value, op in ((start, ">="), (end, "<")):
        if value:
            try:
                datetime.fromisoformat(value)
            except ValueError:
                raise ValueError(f"time_from a time_to ve formátu RRRR-MM-DD nebo RRRR-MM-DD HH:MM, ne {value!r}.") from None
            parts.append(f"{col} {op} '{value}'")
    if not parts:
        raise ValueError("U time_column vyplňte time_from nebo time_to.")
    return " AND ".join(parts)


def check_time_column(conn, schema: str, table: str, column: str) -> dict:
    """Kolik řádků by se při načítání po částech nenačetlo: čas je prázdný nebo není ve formátu RRRR-MM-DD…
    (nebo ho SQL nepřevede na datum). Čte jen počty, ne data."""
    col = _sql_name(column)
    cursor = conn.cursor()
    cursor.execute(
        f"SELECT COUNT(*), "
        f"SUM(CASE WHEN {col} IS NULL THEN 1 ELSE 0 END), "
        f"SUM(CASE WHEN {col} IS NOT NULL AND (CAST({col} AS nvarchar(50)) NOT LIKE "
        f"'[12][0-9][0-9][0-9]-[01][0-9]-[0-3][0-9]%' OR TRY_CONVERT(datetime2, {col}) IS NULL) THEN 1 ELSE 0 END), "
        f"MIN(TRY_CONVERT(datetime2, {col})), MAX(TRY_CONVERT(datetime2, {col})) "
        f"FROM {_sql_name(schema)}.{_sql_name(table)}"
    )
    total, nulls, bad, first, last = cursor.fetchone()
    return {"rows": total, "null": nulls or 0, "bad_format": bad or 0, "min": first, "max": last}


def ingest_sql(run: tuple, source: str, server: str, database: str, schema: str, tables: list, where: str = "",
               time_column: str = "", time_from: str = "", time_to: str = "", watermark_column: str = "") -> list:
    """Vybrané tabulky z Fabric SQL nebo Azure SQL do bronze.<tabulka malými>, každá po dávkách.
    Část tabulky podle času: time_column, time_from (včetně), time_to (bez). where je volitelná další podmínka.
    watermark_to se počítá z watermark_column, jinak z time_column."""
    conditions = [c for c in (time_filter(time_column, time_from, time_to), where) if c]
    condition = " AND ".join(f"({c})" for c in conditions)
    conn = {}
    statuses = []
    for table in tables:
        name = table.lower()

        def read(t: str = table) -> tuple:
            if "conn" not in conn:
                conn["conn"] = sql_connection(server, database)
            return read_sql(conn["conn"], schema, t, condition), None

        statuses.append(ingest_table(read, source, name, f"bronze.{name}", run,
                                     watermark_column=watermark_column or time_column))
    return statuses


# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }

# MARKDOWN ********************

# ## Silver: čtení z Bronze, časy, pseudonymizace, DQ a zápis
#
# Kostra podle `standards/silver.md` a `standards/governance.md`. Silver čte jen z Bronze, převádí čas jen jednou
# (zóna zdroje je v `meta.sources`), DQ kontroluje původní hodnoty před pseudonymizací a zapisuje přes MERGE
# nebo celým znovusestavením.

# CELL ********************

TRUE_VALUES = ["A", "Y", "1", "TRUE"]
FALSE_VALUES = ["N", "0", "FALSE"]
HMAC_KEY_MIN_BYTES = 32  # governance kap. 2, pravidlo 6: klíč alespoň 256 bitů


def ingested_at_utc(column: str = "_ingested_at", dtype: pl.DataType = pl.String) -> pl.Expr:
    """_ingested_at z Bronze na timestamp v UTC. dtype je typ sloupce ve schématu tabulky.

    Text ISO 8601 (notebook i Copy job): oddělovač T nebo mezera, s offsetem, se Z i bez zóny.
    Hodnota bez zóny se bere jako UTC. Timestamp se převezme: se zónou se převede do UTC, bez zóny je to UTC.
    Text, který nejde převést, dá null. read_bronze to kontroluje a skončí chybou.
    """
    value = pl.col(column)
    if isinstance(dtype, pl.Datetime) or dtype == pl.Datetime:
        zone = getattr(dtype, "time_zone", None)
        utc = value.dt.convert_time_zone("UTC") if zone else value.dt.replace_time_zone("UTC")
        return utc.dt.cast_time_unit("us").alias(column)
    if dtype != pl.String:
        raise TypeError(f"Sloupec {column} má typ {dtype}, čekám text ISO 8601 nebo timestamp.")
    text = value.str.strip_chars().str.replace(r"^(\d{4}-\d{2}-\d{2}) ", "${1}T").str.replace(r"Z$", "+00:00")
    base = ("%Y-%m-%dT%H:%M:%S%.f", "%Y-%m-%dT%H:%M:%S")
    aware = [text.str.to_datetime(f + offset, time_unit="us", strict=False).dt.convert_time_zone("UTC")
             for offset in ("%:z", "%z") for f in base]
    naive = [text.str.to_datetime(f, time_unit="us", strict=False).dt.replace_time_zone("UTC") for f in base]
    return pl.coalesce(*aware, *naive).alias(column)


def read_bronze(table: str, since: datetime | None = None) -> pl.DataFrame:
    """Bronze tabulka jako polars DataFrame: názvy sloupců malými písmeny, _ingested_at jako timestamp v UTC.

    _ingested_at se převádí podle typu ve schématu (text i timestamp, viz ingested_at_utc). Když některá
    vyplněná hodnota převést nejde, čtení skončí chybou, aby Silver nedostal null a filtr since nic nezahodil.
    since je watermark z get_watermark(): čtou se jen řádky s _ingested_at >= since. Řádky z hranice se tak
    načtou znovu, write_silver(..., keys=...) z nich nechá jeden řádek na klíč.
    """
    names = column_names(table)
    if not names:
        raise ValueError(f"Tabulka {table} neexistuje.")
    lf = pl.scan_delta(table_uri(table), storage_options=storage_options())
    lf = lf.rename({name: name.lower() for name in names if name != name.lower()})
    dtype = lf.collect_schema().get("_ingested_at")
    if dtype is None:
        raise ValueError(f"Tabulka {table} nemá sloupec _ingested_at.")
    converted = ingested_at_utc(dtype=dtype)
    if dtype == pl.String:
        failed = lf.select((pl.col("_ingested_at").is_not_null() & converted.is_null()).sum()).collect().item()
        if failed:
            raise ValueError(f"Tabulka {table}: {failed} hodnot _ingested_at není text ISO 8601 "
                             "(např. 2026-12-08T05:10:00+00:00), převod na timestamp by dal null.")
    lf = lf.with_columns(converted)
    if since is not None:
        lf = lf.filter(pl.col("_ingested_at") >= since)
    return lf.collect()


def source_timezone(source: str) -> tuple[str, bool]:
    """(zóna zdroje, je ověřená) z meta.sources. V kódu notebooku zóna napevno není (silver.md)."""
    sources = pl.read_delta(table_uri("meta.sources"), storage_options=storage_options())
    rows = sources.filter(pl.col("source") == source).select("source_timezone", "tz_verified").unique()
    if rows.height != 1 or rows["source_timezone"][0] is None:
        raise ValueError(f"meta.sources nemá pro zdroj {source} právě jednu časovou zónu.")
    return rows["source_timezone"][0], bool(rows["tz_verified"][0])


def to_utc(column: str, tz: str) -> pl.Expr:
    """Místní čas zdroje na timestamp v UTC. Neexistující čas při přechodu na letní čas je null.

    Funguje i pro sloupec, který Bronze uložil jako timestamp označený UTC, i když je to místní čas zdroje.
    """
    local = pl.col(column).dt.replace_time_zone(tz, ambiguous="earliest", non_existent="null")
    return local.dt.convert_time_zone("UTC").alias(column)


def clean_text(column: str) -> pl.Expr:
    """Text bez mezer na okrajích, prázdný řetězec je null (silver.md)."""
    value = pl.col(column).str.strip_chars()
    return pl.when(value == "").then(None).otherwise(value).alias(column)


def to_bool(column: str) -> pl.Expr:
    """A, Y, 1, true -> true; N, 0, false -> false; jinak null (silver.md). Na null patří DQ pravidlo."""
    value = pl.col(column).cast(pl.String).str.strip_chars().str.to_uppercase()
    return pl.when(value.is_in(TRUE_VALUES)).then(True).when(value.is_in(FALSE_VALUES)).then(False).alias(column)


def hmac_key(key_vault_url: str, secret_name: str) -> bytes:
    """HMAC klíč z Key Vault pod identitou běhu. Klíč nevypisujte, neukládejte a nevracejte z notebooku.

    Prázdné nebo krátké tajemství odmítne: governance chce klíč alespoň 256 bitů, tedy 32 bajtů.
    """
    if not (key_vault_url and secret_name):
        raise ValueError("Chybí key_vault_url nebo název tajemství s HMAC klíčem.")
    key = notebookutils.credentials.getSecret(key_vault_url, secret_name).encode("utf-8")
    if len(key) < HMAC_KEY_MIN_BYTES:
        raise ValueError(f"HMAC klíč v Key Vault je kratší než {HMAC_KEY_MIN_BYTES} bajtů (256 bitů).")
    return key


def normalize_identity(value: str) -> str:
    """Normalizace před hashováním: Unicode NFC, jedna mezera mezi slovy, bez rozdílu velkých a malých písmen."""
    return " ".join(unicodedata.normalize("NFC", value).split()).casefold()


def pseudonymize(column: str, domain: str, key: bytes, alias: str) -> pl.Expr:
    """HMAC-SHA256 pseudonym. domain (passenger, document...) odděluje identity (governance, metoda hash).

    Chybějící hodnota dá null, na který patří DQ varování key_incomplete.
    """
    def digest(value) -> str | None:
        text = normalize_identity(str(value))
        return hmac.new(key, f"{domain}|{text}".encode(), hashlib.sha256).hexdigest() if text else None

    return pl.col(column).map_elements(digest, return_dtype=pl.String).alias(alias)


def load_dq_rules(target_table: str) -> list[dict]:
    """Aktivní pravidla z meta.dq_rule pro cílovou tabulku.

    Sloupce: rule_id, target_table, column_name, description, severity (warning | quarantine),
    expression (SQL podmínka pro polars, pravdivá u vadného řádku), is_active.
    """
    dt = open_table("meta.dq_rule")
    if dt is None:
        return []
    rules = pl.from_arrow(dt.to_pyarrow_table())
    return rules.filter((pl.col("target_table") == target_table) & pl.col("is_active")).to_dicts()


def apply_dq(df: pl.DataFrame, target_table: str, run_id: str, key_columns: list[str]) -> tuple[pl.DataFrame, int]:
    """Vyhodnotí DQ pravidla nad původními hodnotami, ještě před pseudonymizací (governance, Silver pravidlo 1).

    warning: kód pravidla se přidá do _dq_issues (oddělené ;, null = bez nálezu).
    quarantine: řádek se přesune do silver.quarantine_<tabulka>.
    Výsledky jdou do meta.dq_results. Vrátí (řádky pro Silver, počet řádků v karanténě).
    """
    rules = load_dq_rules(target_table)
    evaluated_at = datetime.now(timezone.utc)
    flags = {rule["rule_id"]: f"__dq_{rule['rule_id']}" for rule in rules}
    data_columns = df.columns
    if rules:
        df = df.with_columns([pl.sql_expr(r["expression"]).fill_null(False).alias(flags[r["rule_id"]]) for r in rules])

    warnings = [pl.when(pl.col(flags[r["rule_id"]])).then(pl.lit(r["rule_id"]))
                for r in rules if r["severity"] == "warning"]
    issues = pl.concat_str(warnings, separator=";", ignore_nulls=True) if warnings else pl.lit(None, pl.String)
    df = df.with_columns(pl.when(issues == "").then(None).otherwise(issues).alias("_dq_issues"))

    results, quarantine = [], []
    for rule in rules:
        failed = df.filter(pl.col(flags[rule["rule_id"]]))
        results.append({"run_id": run_id, "rule_id": rule["rule_id"], "target_table": target_table,
                        "rows_checked": df.height, "rows_failed": failed.height, "evaluated_at": evaluated_at})
        if rule["severity"] == "quarantine" and failed.height:
            quarantine.append(failed.select(
                pl.concat_str([pl.col(k).cast(pl.String) for k in key_columns], separator="|").alias("row_key"),
                pl.lit(rule["rule_id"]).alias("rule_id"),
                pl.lit(run_id).alias("run_id"),
                pl.lit(rule["description"]).alias("reason"),
                pl.struct(data_columns).struct.json_encode().alias("row_content"),
                pl.lit(evaluated_at).alias("quarantined_at"),
            ))
    if results:
        append_table("meta.dq_results", pa.Table.from_pylist(results))
    if quarantine:
        append_table(f"silver.quarantine_{target_table.partition('.')[2]}", pl.concat(quarantine).to_arrow())

    blocking = [pl.col(flags[r["rule_id"]]) for r in rules if r["severity"] == "quarantine"]
    clean = df.filter(~pl.any_horizontal(blocking)) if blocking else df
    return clean.drop(list(flags.values())), df.height - clean.height


NESTED_TYPES = (pl.List, pl.Array, pl.Struct, pl.Object)


def latest_per_key(df: pl.DataFrame, keys: list[str]) -> pl.DataFrame:
    """Jeden řádek na klíč: vyhrává řádek s nejnovějším _ingested_at.

    Bronze drží po dvou načteních dvě verze téhož klíče (Bronze kap. 2.1), MERGE je sám neodstraní.
    Při shodě _ingested_at rozhodne _run_id a pak ostatní sloupce, takže výsledek nezávisí na pořadí řádků.
    Řádky s chybějícím klíčem se neslučují, patří na ně DQ pravidlo.
    """
    first = [c for c in ("_ingested_at", "_run_id") if c in df.columns]
    rest = [c for c, dtype in df.schema.items() if c not in first and not isinstance(dtype, NESTED_TYPES)]
    has_key = pl.all_horizontal(pl.col(k).is_not_null() for k in keys)
    newest = (df.filter(has_key).sort(first + rest, descending=True, nulls_last=True)
              .unique(subset=keys, keep="first", maintain_order=True))
    return pl.concat([newest, df.filter(~has_key)])


def write_silver(df: pl.DataFrame, target_table: str, keys: list[str] | None = None) -> int:
    """Zápis do Silver. S keys MERGE podle klíče tabulky, bez keys celé znovusestavení (overwrite).

    S keys se před zápisem nechá jeden řádek na klíč, ten s nejnovějším _ingested_at (latest_per_key).
    Platí to pro první zápis i pro MERGE: MERGE se dvěma zdrojovými řádky na jeden klíč skončí chybou.
    Znovusestavení bez keys se používá u tabulek z Fabric SQL, které se sestaví jednou z Bronze (silver.md).
    Opakované spuštění se stejnými vstupy dá stejný výsledek. Vrátí počet zapsaných řádků.
    """
    if not target_table.startswith("silver."):
        raise ValueError("write_silver zapisuje jen do schématu silver.")
    if keys:
        rows_in = df.height
        df = latest_per_key(df, keys)
        if df.height != rows_in:
            print(f"{target_table}: {rows_in - df.height} starších verzí téhož klíče se nezapisuje")
    data = df.to_arrow()
    existing = open_table(target_table)
    if keys and existing is not None:
        predicate = " AND ".join(f"t.{k} = s.{k}" for k in keys)
        (existing.merge(data, predicate, source_alias="s", target_alias="t")
            .when_matched_update_all().when_not_matched_insert_all().execute())
    else:
        write_deltalake(table_uri(target_table), data, mode="overwrite", schema_mode="overwrite",
                        storage_options=storage_options())
    return df.height


WATERMARK_SCHEMA = pa.schema([
    ("target_table", pa.string()),
    ("watermark", pa.timestamp("us", tz="UTC")),
    ("run_id", pa.string()),
    ("updated_at", pa.timestamp("us", tz="UTC")),
])


def get_watermark(target_table: str) -> datetime | None:
    """Poslední zpracované _ingested_at pro cílovou tabulku z meta.watermarks, nebo None (první běh)."""
    dt = open_table("meta.watermarks")
    if dt is None:
        return None
    values = dt.to_pyarrow_dataset().to_table(columns=["watermark"], filter=ds.field("target_table") == target_table)
    return pc.max(values.column(0)).as_py()


def set_watermark(target_table: str, watermark: datetime | None, run_id: str) -> None:
    """Zapíše nový watermark po úspěšném zápisu do Silver. Bez nových řádků (None) nic nezapíše."""
    if watermark is None:
        return
    row = {"target_table": target_table, "watermark": watermark, "run_id": run_id,
           "updated_at": datetime.now(timezone.utc)}
    append_table("meta.watermarks", pa.Table.from_pylist([row], schema=WATERMARK_SCHEMA))

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }

# MARKDOWN ********************

# ## Export
#
# Volající notebook si funkce převezme jedním řádkem `common = globals()["common"]`.

# CELL ********************

common = SimpleNamespace(
    # společné
    use_lakehouse=use_lakehouse, lakehouse_path=lakehouse_path, storage_options=storage_options,
    table_uri=table_uri, open_table=open_table, column_names=column_names, append_table=append_table,
    start_run=start_run, log_run=log_run, count_status=count_status, safe_error=safe_error, print_error=print_error,
    # Bronze
    save_file=save_file, read_file=read_file, download=download, fetch_raw=fetch_raw,
    csv_to_table=csv_to_table, json_to_table=json_to_table, columns_to_rows=columns_to_rows,
    bronze_columns=bronze_columns, count_run_rows=count_run_rows, find_column=find_column, run_max=run_max,
    write_bronze=write_bronze,
    # Bronze ingest a SQL
    ingest_table=ingest_table, ingest_files=ingest_files, ingest_api=ingest_api, ingest_sql=ingest_sql, finish=finish,
    sql_connection=sql_connection, read_sql=read_sql, time_filter=time_filter, check_time_column=check_time_column,
    # Silver
    ingested_at_utc=ingested_at_utc, read_bronze=read_bronze, source_timezone=source_timezone, to_utc=to_utc,
    clean_text=clean_text, to_bool=to_bool, hmac_key=hmac_key, pseudonymize=pseudonymize,
    apply_dq=apply_dq, latest_per_key=latest_per_key, write_silver=write_silver,
    get_watermark=get_watermark, set_watermark=set_watermark,
)

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }
