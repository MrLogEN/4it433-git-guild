# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "jupyter",
# META     "jupyter_kernel_name": "python3.12"
# META   }
# META }

# MARKDOWN ********************

# # nb_bronze_ingest
#
# Univerzální Bronze notebook guildy Git, CI/CD a governance. Čistý Python bez Sparku.
# Co a odkud načíst, určují jen parametry z pipeline `pl_bronze_ingest`, kód se nemění.
#
# | `source_type` | Zdroj | Výsledek |
# | --- | --- | --- |
# | `sql` | Fabric SQL, Azure SQL | `bronze.<tabulka>`, názvy ze zdroje malými písmeny |
# | `api` | JSON API (Open-Meteo, Nager.Date) | `bronze.<kód zdroje>_<target_table>`, surová odpověď ve `Files/`, sloupec `_observed_at` |
# | `file` | CSV nebo ZIP s CSV (GTFS, ČSÚ) | `bronze.<kód zdroje>_<soubor>`, surový soubor ve `Files/`, sloupec `_snapshot_date` |
#
# Pro každou cílovou tabulku:
#
# 1. Načte data ze zdroje beze změny hodnot. Časy se nepřevádí, `TIME` se ukládá jako text `HH:MM:SS`.
# 2. Převede názvy sloupců na `snake_case` a přidá technické sloupce `_source`, `_ingested_at`, `_run_id`.
# 3. Zapíše řádky do `bronze` jen přidáním (append-only): existující řádky se nikdy nemění ani nemažou.
#    Nový sloupec ve zdroji se do tabulky přidá.
# 4. Zapíše jeden řádek do `meta.run_log`, při úspěchu i při chybě.
#
# Když některá tabulka selže, notebook na konci skončí chybou, aby ji pipeline označila jako Failed.
#
# Každé spuštění řádky přidá. Fabric SQL se podle rozhodnutí lektorů načítá jen jednou, Azure SQL dvakrát
# a velké tabulky po částech (parametr `sql_where`), každá část jen jednou.

# CELL ********************

import csv
import io
import json
import re
import struct
import traceback
import unicodedata
import urllib.parse
import uuid
import zipfile
from datetime import datetime, time, timezone
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urlsplit

import pyarrow as pa
import requests
from deltalake import write_deltalake

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }

# PARAMETERS CELL ********************

lakehouse = "lh_team_00"  # lakehouse týmu, do kterého se zapisuje
source_type = "sql"  # sql | api | file
source_code = "sql4it433"  # kód zdroje podle konvence pojmenování
run_id = ""  # ID běhu z pipeline, prázdné = vygeneruje se nové
pipeline_run_id = ""  # @pipeline().RunId, prázdné = ruční spuštění
http_headers = "{}"  # JSON konfigurace hlaviček pro API nebo soubor, bez tajných hodnot

# source_type = "sql"
sql_server = ""  # např. sqlsrv4it433.database.windows.net
sql_database = ""  # např. sqdb4it433
sql_schema = "dbo"  # schéma ve zdroji, u Azure SQL src
source_tables = ""  # tabulky oddělené čárkou, např. CESTUJICI,REVIZOR
sql_where = ""  # volitelně načtení po částech, např. CREATED_AT >= '2026-01-01' AND CREATED_AT < '2026-02-01'

# source_type = "api"
api_url = ""  # celé URL včetně parametrů
json_path = ""  # kde jsou v odpovědi záznamy, klíče oddělené tečkou (např. hourly), prázdné = celá odpověď
target_table = ""  # entita v názvu tabulky: bronze.<source_code>_<target_table>

# source_type = "file"
file_url = ""  # URL souboru CSV nebo ZIP
file_members = ""  # u ZIP soubory k načtení oddělené čárkou, např. agency.txt,routes.txt,stops.txt
csv_separator = ","
csv_encoding = "utf-8-sig"

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }

# CELL ********************

NOTEBOOK = "nb_bronze_ingest"
TARGET_SCHEMA = "bronze"

run_id = run_id or str(uuid.uuid4())
pipeline_run_id = pipeline_run_id or None
ingested_at = datetime.now(timezone.utc)  # stejný čas pro všechny tabulky běhu
run_date = ingested_at.date()

# Zápis do lakehouse přes OneLake. Token se získá za běhu, v kódu žádný není.
LAKEHOUSE_PATH = notebookutils.lakehouse.getWithProperties(lakehouse)["properties"]["abfsPath"]
STORAGE = {"bearer_token": notebookutils.credentials.getToken("storage"), "use_fabric_endpoint": "true"}


def split_list(value: str) -> list:
    return [v.strip() for v in value.split(",") if v.strip()]


print(f"run_id: {run_id}, zdroj: {source_code} ({source_type})")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }

# CELL ********************

# ---------- Převody na tabulku ----------

def normalize_name(name: str) -> str:
    """Název sloupce nebo tabulky na snake_case bez diakritiky (countryCode -> country_code)."""
    name = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", str(name))
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^0-9A-Za-z]+", "_", name).strip("_").lower() or "column"


def safe_array(values: list) -> pa.Array:
    """Pole s typem odvozeným z hodnot. Smíšené typy jako text, prázdný sloupec jako text (Delta neumí typ null)."""
    try:
        arr = pa.array(values)
    except (pa.ArrowInvalid, pa.ArrowTypeError):
        arr = pa.array([None if v is None else str(v) for v in values], pa.string())
    return arr.cast(pa.string()) if pa.types.is_null(arr.type) else arr


def flatten(record: dict, prefix: str = "") -> dict:
    """Vnořené klíče se spojí podtržítkem, seznamy zůstanou jako JSON text."""
    out = {}
    for key, value in record.items():
        name = f"{prefix}_{key}" if prefix else str(key)
        if isinstance(value, dict):
            out.update(flatten(value, name))
        elif isinstance(value, list):
            out[name] = json.dumps(value, ensure_ascii=False)
        else:
            out[name] = value
    return out


def records_to_table(records: list) -> pa.Table:
    rows = [flatten(r) if isinstance(r, dict) else {"value": r} for r in records]
    columns = list(dict.fromkeys(k for r in rows for k in r))  # všechny klíče ze všech řádků
    return pa.table({c: safe_array([r.get(c) for r in rows]) for c in columns})


def records_from_json(data, path: str) -> list:
    for key in [p for p in path.split(".") if p]:
        data = data[key]
    if isinstance(data, dict) and data and all(isinstance(v, list) for v in data.values()):
        keys = list(data)  # sloupcový tvar (např. Open-Meteo hourly) -> řádky
        return [dict(zip(keys, values, strict=True)) for values in zip(*data.values(), strict=True)]
    return [data] if isinstance(data, dict) else data


def csv_to_table(content: bytes) -> pa.Table:
    """CSV jako text, hodnoty beze změny (např. úvodní nuly v kódech zůstanou)."""
    reader = csv.DictReader(io.StringIO(content.decode(csv_encoding)), delimiter=csv_separator)
    return records_to_table([{k: (v if v != "" else None) for k, v in row.items()} for row in reader])

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }

# CELL ********************

# ---------- Čtení ze zdrojů ----------

_cache = {}


def cached(key: str, load):
    """Výsledek nebo chyba se pamatuje, aby se zdroj nevolal pro každou tabulku znovu."""
    if key not in _cache:
        try:
            _cache[key] = load()
        except Exception as e:
            _cache[key] = e
    if isinstance(_cache[key], Exception):
        raise _cache[key]
    return _cache[key]


def save_raw(content: bytes, folder: str, path: str) -> bool:
    """Publikuje až celý soubor a nepřepíše soubor uložený jiným během."""
    fs = notebookutils.fs
    fs.mkdirs(folder)
    staged = f"{folder}/.raw-{uuid.uuid4().hex}.tmp"
    with TemporaryDirectory() as temp_dir:
        local = Path(temp_dir) / "raw"
        local.write_bytes(content)
        try:
            if not fs.cp(local.as_uri(), staged):
                raise OSError("Nepodařilo se nahrát raw soubor do OneLake.")
            if fs.mv(staged, path, False, False):
                return True
        except Exception:
            if not fs.exists(path):
                raise
        finally:
            if fs.exists(staged):
                fs.rm(staged)
    if not fs.exists(path):
        raise OSError("Nepodařilo se uložit raw soubor do cílové cesty.")
    return False


def sql_connection():
    """Přihlášení tokenem přihlášeného uživatele nebo identity pipeline, žádné heslo v kódu."""
    import pyodbc

    token = notebookutils.credentials.getToken("https://database.windows.net/").encode("utf-16-le")
    token_struct = struct.pack(f"<I{len(token)}s", len(token), token)
    return pyodbc.connect(
        f"Driver={{ODBC Driver 18 for SQL Server}};Server={sql_server},1433;Database={sql_database};"
        "Encrypt=yes;TrustServerCertificate=no;",
        attrs_before={1256: token_struct},  # 1256 = SQL_COPT_SS_ACCESS_TOKEN
    )


def sql_column(values: list, description: tuple) -> pa.Array:
    py_type, precision, scale = description[1], description[4], description[5]
    try:
        if py_type is time:  # Delta nemá typ TIME
            return pa.array([None if v is None else v.isoformat() for v in values], pa.string())
        if py_type is datetime:  # čas beze změny, SQL endpoint neumí timestamp bez zóny
            return pa.array(values, pa.timestamp("us", tz="UTC"))
        if py_type is Decimal and precision and precision <= 38:
            return pa.array(values, pa.decimal128(precision, scale or 0))
    except (pa.ArrowInvalid, pa.ArrowTypeError, OverflowError):
        pass
    return safe_array(values)


def request_headers(url: str) -> tuple[dict[str, str], bool]:
    config = json.loads(http_headers or "{}")
    if not isinstance(config, dict) or config.keys() - {"headers", "key_vault_url", "secrets"}:
        raise ValueError("http_headers musí být JSON objekt s klíči headers, key_vault_url nebo secrets.")
    headers = config.get("headers", {})
    secrets = config.get("secrets", {})
    for values in (headers, secrets):
        if not isinstance(values, dict) or not all(isinstance(value, str) for value in values.values()):
            raise ValueError("headers a secrets musí mapovat názvy hlaviček na text.")
    names = [name.lower() for name in [*headers, *secrets]]
    if len(set(names)) != len(names):
        raise ValueError("Názvy HTTP hlaviček se nesmějí opakovat ani s jinou velikostí písmen.")
    if secrets:
        vault_url = config.get("key_vault_url")
        if not isinstance(vault_url, str) or urllib.parse.urlsplit(vault_url).scheme != "https":
            raise ValueError("Pro tajné hlavičky je potřeba HTTPS adresa Key Vault v key_vault_url.")
        if urllib.parse.urlsplit(url).scheme != "https":
            raise ValueError("Tajné hlavičky lze posílat jen na HTTPS adresu.")
        for name, secret in secrets.items():
            headers[name] = notebookutils.credentials.getSecret(vault_url, secret)
    for name, value in headers.items():
        try:
            requests.utils.check_header_validity((name, value))
            value.encode("latin-1")
        except (requests.exceptions.InvalidHeader, UnicodeEncodeError):
            raise ValueError("Neplatný název nebo hodnota HTTP hlavičky.") from None
    return headers, bool(secrets)


def read_sql(table: str) -> pa.Table:
    if not (sql_server and sql_database):
        raise ValueError("Chybí parametr sql_server nebo sql_database.")
    conn = cached("sql", sql_connection)
    query = f"SELECT * FROM [{sql_schema}].[{table}]"
    if sql_where:
        query += f" WHERE {sql_where}"
    cursor = conn.cursor()
    cursor.execute(query)
    rows = cursor.fetchall()
    columns = list(zip(*rows, strict=True)) if rows else [[] for _ in cursor.description]
    return pa.table({d[0]: sql_column(list(c), d) for d, c in zip(cursor.description, columns, strict=True)})


def download(url: str, folder: str, path: str) -> tuple[bytes, datetime] | None:
    """Stáhne URL jednou za běh, uloží surová data do Files a vrátí (obsah, čas odpovědi)."""
    headers, has_secrets = request_headers(url)
    response = requests.get(url, headers=headers, timeout=300, allow_redirects=not has_secrets)
    if has_secrets and response.is_redirect:
        raise ValueError("Pro stahování s tajnou hlavičkou použijte cílové URL bez přesměrování.")
    observed_at = datetime.now(timezone.utc)
    response.raise_for_status()
    if save_raw(response.content, folder, path):
        return response.content, observed_at
    return None


def load_raw(url: str) -> tuple:
    """Přečte dnešní raw soubor nebo stáhne a uloží původní obsah."""
    filename = unquote(urlsplit(url).path.rstrip("/").rsplit("/", 1)[-1]) or "odpoved"
    if filename in {".", ".."} or "/" in filename or "\\" in filename:
        raise ValueError("URL neobsahuje platný název raw souboru.")
    if source_type == "api" and "." not in filename:
        filename += ".json"
    folder = f"{LAKEHOUSE_PATH}/Files/raw/{source_code}/{run_date.isoformat()}"
    path = f"{folder}/{filename}"
    fs = notebookutils.fs
    if not fs.exists(path):
        downloaded = download(url, folder, path)
        if downloaded is not None:
            return downloaded

    with TemporaryDirectory() as temp_dir:
        local = Path(temp_dir) / "raw"
        if not fs.cp(path, local.as_uri()):
            raise OSError("Nepodařilo se načíst uložený raw soubor z OneLake.")
        content = local.read_bytes()
    file_info = next((info for info in fs.ls(folder) if info.name == filename), None)
    modified_at = getattr(file_info, "modifyTime", None)
    observed_at = datetime.fromtimestamp(modified_at / 1000, timezone.utc) if modified_at else None
    return content, observed_at


def read_api() -> tuple:
    if not (api_url and target_table):
        raise ValueError("Chybí parametr api_url nebo target_table.")
    content, observed_at = cached(api_url, lambda: load_raw(api_url))
    return records_to_table(records_from_json(json.loads(content), json_path)), observed_at


def read_file(member: str) -> pa.Table:
    if not file_url:
        raise ValueError("Chybí parametr file_url.")
    content, _ = cached(file_url, lambda: load_raw(file_url))
    if zipfile.is_zipfile(io.BytesIO(content)):
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            return csv_to_table(archive.read(member))
    return csv_to_table(content)

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }

# CELL ********************

# ---------- Zápis do Bronze a meta.run_log ----------

RUN_LOG_SCHEMA = pa.schema([
    ("run_id", pa.string()),
    ("pipeline_run_id", pa.string()),
    ("notebook", pa.string()),
    ("source", pa.string()),
    ("target_table", pa.string()),
    ("status", pa.string()),
    ("started_at", pa.timestamp("us", tz="UTC")),
    ("finished_at", pa.timestamp("us", tz="UTC")),
    ("rows_read", pa.int64()),
    ("rows_written", pa.int64()),
    ("rows_quarantined", pa.int64()),
    ("error_message", pa.string()),
])


def add_technical_columns(tbl: pa.Table, source: str, extra: dict) -> pa.Table:
    """Názvy sloupců na snake_case a technické sloupce. extra = _snapshot_date nebo _observed_at."""
    names, seen = [], set()
    for c in tbl.column_names:
        name = normalize_name(c)
        while name in seen:  # dva různé názvy ze zdroje by mohly dát stejný výsledek
            name += "_"
        seen.add(name)
        names.append(name)
    tbl = tbl.rename_columns(names)
    n = tbl.num_rows
    tbl = tbl.append_column("_source", pa.array([source] * n, pa.string()))
    tbl = tbl.append_column("_ingested_at", pa.array([ingested_at.isoformat()] * n, pa.string()))
    tbl = tbl.append_column("_run_id", pa.array([run_id] * n, pa.string()))
    if "_snapshot_date" in extra:
        tbl = tbl.append_column("_snapshot_date", pa.array([extra["_snapshot_date"]] * n, pa.date32()))
    if "_observed_at" in extra:
        tbl = tbl.append_column("_observed_at", pa.array([extra["_observed_at"]] * n, pa.timestamp("us", tz="UTC")))
    return tbl


def safe_error(e: BaseException) -> str:
    """Text chyby pro meta.run_log: typ chyby, bezpečný kód a funkce, kde chyba vznikla.

    Text výjimky se nezapisuje nikdy. Zpráva z HTTP klienta může obsahovat URL s tokenem,
    zpráva z ovladače databáze nebo z převodu typů hodnotu z řádku, tedy i osobní údaj.
    Detail chyby vypisuje print_error() jen do výstupu notebooku.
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
    """Vypíše celou chybu do výstupu notebooku, aby šla dohledat bez nového spuštění.

    Výstup vidí jen členové workspace, do Gitu ani do meta.run_log se neukládá.
    Parametry za otazníkem v URL se skrývají, protože v nich bývá token.
    """
    text = "".join(traceback.format_exception(type(e), e, e.__traceback__))
    text = re.sub(r"(https?://[^\s?'\"<>]+)\?[^\s'\"<>]*", r"\1?<skryto>", text)
    print(f"CHYBA při načítání {target}:\n{text}")


def append(tbl: pa.Table, path: str) -> None:
    """Jen přidání řádků. Existující řádky se nemění ani nemažou, nový sloupec ze zdroje se přidá."""
    write_deltalake(f"{LAKEHOUSE_PATH}/Tables/{path}", tbl, mode="append", schema_mode="merge",
                    storage_options=STORAGE)


def load(source_object: str, target: str, read) -> str:
    """Načte jednu cílovou tabulku a zapíše řádek do meta.run_log. read() vrací (tabulka, extra)."""
    entry = {
        "run_id": run_id,
        "pipeline_run_id": pipeline_run_id,
        "notebook": NOTEBOOK,
        "source": source_code,
        "target_table": f"{TARGET_SCHEMA}.{target}",
        "started_at": datetime.now(timezone.utc),
        "rows_read": 0,
        "rows_written": 0,
        "rows_quarantined": 0,
    }
    try:
        tbl, extra = read()
        entry["rows_read"] = tbl.num_rows
        tbl = add_technical_columns(tbl, f"{source_code}.{source_object}", extra)
        append(tbl, f"{TARGET_SCHEMA}/{target}")
        entry["rows_written"] = tbl.num_rows
        entry.update(status="SUCCESS", error_message=None)
    except Exception as e:
        entry.update(status="FAILED", error_message=safe_error(e))
        print_error(e, entry["target_table"])
    finally:
        entry["finished_at"] = datetime.now(timezone.utc)
        append(pa.Table.from_pylist([entry], schema=RUN_LOG_SCHEMA), "meta/run_log")
    print(f"{entry['status']:7} | {entry['target_table']:35} | zapsáno: {entry['rows_written']}")
    return entry["status"]

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }

# CELL ********************

# ---------- Běh ----------

results = []

if source_type == "sql":
    for table in split_list(source_tables):
        results.append(load(table, normalize_name(table), lambda t=table: (read_sql(t), {})))

elif source_type == "api":
    def read_api_with_time():
        tbl, observed_at = read_api()
        return tbl, {"_observed_at": observed_at}

    results.append(load(target_table, f"{source_code}_{normalize_name(target_table)}", read_api_with_time))

elif source_type == "file":
    members = split_list(file_members) or split_list(target_table)
    for member in members:
        entity = normalize_name(member.rsplit(".", 1)[0])
        results.append(load(member, f"{source_code}_{entity}",
                            lambda m=member: (read_file(m), {"_snapshot_date": run_date})))

else:
    raise ValueError(f"Neznámý source_type '{source_type}', povolené jsou sql, api, file.")

if not results:
    raise ValueError("Nic k načtení: vyplňte source_tables, target_table nebo file_members.")

failed = results.count("FAILED")
if failed:
    raise RuntimeError(f"Selhalo {failed} z {len(results)} tabulek, viz meta.run_log")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }
