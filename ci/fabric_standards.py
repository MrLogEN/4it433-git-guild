import ast
import os
import re
import subprocess
import sys

def prop(v):  # escapování hodnot ve workflow commands
    return str(v).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A").replace(":", "%3A").replace(",", "%2C")

STD = "https://github.com/MrLogEN/4it433-git-guild/blob/main/standards/"
SNAKE = r"[a-z0-9]+(?:_[a-z0-9]+)*"
# standards/pojmenovani_tabulek.md, Položky ve Fabricu. Složka položky v Gitu je <název>.<typ>.
ITEMS = {
    "Lakehouse": (r"lh_team_\d+", "lh_team_<číslo>"),
    "Notebook": (rf"nb_(?:(?:ingest|bronze|silver|dq|gov|explore)_{SNAKE}|common)",
                 "nb_ingest_<zdroj>, nb_bronze_<účel>, nb_silver|dq|gov_<název>, nb_explore_<téma> nebo nb_common"),
    "DataPipeline": (rf"pl_{SNAKE}", "pl_<účel>"),
    "CopyJob": (rf"cj_{SNAKE}", "cj_<zdroj>"),
    "Environment": (rf"env_{SNAKE}", "env_<účel>"),
}
ITEM_DIR = re.compile(rf"^(.+)\.({'|'.join(ITEMS)})$")
DATA_EXT = (".parquet", ".csv")  # data se do Gitu necommitují (AGENTS.md, README)
SCHEMAS = ("bronze", "silver", "meta")
# Názvy tabulek se hledají jen v řetězcích kódu, ne v komentářích a docstrinzích.
# bronze.x, silver.x, meta.x v libovolné velikosti písmen a cesty Tables/<schéma>/<tabulka>.
# {} je vložená hodnota f-stringu (f"bronze.{t}"), ta se přeskočí.
TABLE = re.compile(r"(?<![\w.])(bronze|silver|meta)\.(\w+)(?![{\w])", re.I)
TABLE_PATH = re.compile(r"Tables/(\w+)/(\w+)(?![{\w])")
# Jiné schéma (dbo.x) se hlásí jen u zápisu, čtení ze zdrojové SQL databáze (dbo) je v pořádku.
# Zápis = řetězec <schéma>.<tabulka> v argumentu funkce, v klíčovém argumentu nebo v proměnné,
# jejíž název to naznačuje (write_deltalake, append_table, target_table=, TARGET = …).
WRITE = re.compile(r"write|append|save|insert|merge|target", re.I)
WRITE_TABLE = re.compile(r"([^\W\d]\w*)\.(\w+|\{\})")  # schéma nezačíná číslicí ("1.5")
LIST_METHODS = {"append", "insert"}  # seznam.append("t.sloupec") není zápis tabulky
# shortcut: soubory se poznají jen podle přípony z tohoto seznamu, při falešném nálezu ji doplňte.
FILE_EXT = {"csv", "json", "geojson", "parquet", "txt", "zip", "xlsx", "xml", "py", "delta"}
# Bronze (zásady, bod 5) a Silver (Notebook a běh): Python notebook bez Sparku.
SPARK_META = re.compile(r'^# META\s+"(?:name|language_group)":\s*"synapse_pyspark"')
SPARK_MAGIC = re.compile(r"^(?:# MAGIC\s+)?%%(?:sql|pyspark|spark|sparkr)\b")
SPARK = "notebook používá Spark, povolený je jen Python notebook"
# Silver, kap. 8: knihovny jsou v prostředí env_python, neinstalují se v notebooku.
PIP_MAGIC = re.compile(r"^(?:# MAGIC\s+)?[%!]\s*(?:pip|conda)\b")
# Řádkový magic příkaz (%run nb_common) není Python. Fabric ho v Python notebooku ukládá jako holý řádek,
# proto se před rozborem kódu zakomentuje. Počet řádků se nemění, čísla řádků v nálezech sedí.
LINE_MAGIC = re.compile(r"^%(?=[A-Za-z])", re.M)
# Silver, kap. 8: Silver čte jen z Bronze a Files/, ke zdroji se nepřipojuje.
SOURCE_MODULES = {"pyodbc", "pymssql", "sqlalchemy", "requests", "httpx", "urllib", "urllib3", "aiohttp"}
SOURCE_SAFE = {"urllib.parse"}  # jen skládání a rozbor URL, k ničemu se nepřipojuje
SOURCE_CALLS = re.compile(r"sql_connection|read_sql|download|fetch_raw|ingest_\w+")
SOURCE = "Silver se připojuje ke zdroji ({}), číst smí jen z bronze.* a Files/"

enforced = os.environ["ENFORCE_FABRIC"] == "true"
level = "error" if enforced else "warning"
findings = []  # (soubor, řádek, problém)

def table_problem(schema, name):
    if schema.lower() in SCHEMAS and schema not in SCHEMAS:
        return f"schéma `{schema}` piš malými písmeny: `{schema.lower()}.{name}`"
    if schema not in SCHEMAS:
        return f"schéma `{schema}` není povolené, jen {', '.join(SCHEMAS)}"
    if not re.fullmatch(SNAKE, name):
        return f"`{schema}.{name}` není snake_case malými písmeny bez diakritiky"
    if re.match(r"(bronze|silver|meta)_", name):
        return f"`{schema}.{name}` opakuje prefix vrstvy, vrstvu určuje schéma"
    if re.match(r"(ref|map)_", name) and schema != "silver":
        return f"`{schema}.{name}`: prefixy `ref_` a `map_` patří jen do schématu `silver`"
    if name.startswith("quarantine_") and schema == "meta":
        return f"`{schema}.{name}`: karanténa patří do schématu své vrstvy (`bronze` nebo `silver`)"
    return None

def code_strings(tree):
    """(řádek, text, je to cíl zápisu) pro řetězce v kódu. Docstringy a komentáře v AST nejsou."""
    def visit(node, write):
        if isinstance(node, ast.Expr) and isinstance(node.value, (ast.Constant, ast.JoinedStr)):
            return  # samostatný řetězec je docstring
        if isinstance(node, ast.JoinedStr):
            yield node.lineno, "".join(v.value if isinstance(v, ast.Constant) else "{}" for v in node.values), write
            return
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            yield node.lineno, node.value, write
            return
        if isinstance(node, ast.Call):
            func = node.func
            name = getattr(func, "attr", None) or getattr(func, "id", "")
            write = write or (name not in LIST_METHODS and bool(WRITE.search(name)))
        elif isinstance(node, ast.keyword):
            write = write or bool(WRITE.search(node.arg or ""))
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            write = write or any(WRITE.search(t.id) for t in targets if isinstance(t, ast.Name))
        for child in ast.iter_child_nodes(node):
            yield from visit(child, write)
    yield from visit(tree, False)

def uses_spark(node):
    if isinstance(node, ast.Import):
        return any(a.name.split(".")[0] == "pyspark" for a in node.names)
    if isinstance(node, ast.ImportFrom):
        return not node.level and (node.module or "").split(".")[0] == "pyspark"
    return isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "spark"

def source_access(node):
    """Název modulu nebo funkce, kterou se notebook připojuje ke zdroji, jinak None."""
    if isinstance(node, ast.Import):
        return next((a.name for a in node.names
                     if a.name not in SOURCE_SAFE and a.name.split(".")[0] in SOURCE_MODULES), None)
    if isinstance(node, ast.ImportFrom):
        module = node.module or ""
        return module if not node.level and module not in SOURCE_SAFE and module.split(".")[0] in SOURCE_MODULES else None
    if isinstance(node, ast.Call):
        name = getattr(node.func, "attr", None) or getattr(node.func, "id", "")
        return name if SOURCE_CALLS.fullmatch(name) else None
    return None

def notebook_problems(text, silver=False):
    """(řádek, problém) v obsahu notebooku. silver: navíc pravidla Silver kap. 8."""
    problems = [(no, SPARK) for no, line in enumerate(text.splitlines(), 1)
                if SPARK_META.match(line) or SPARK_MAGIC.match(line)]
    if silver:
        problems += [(no, "instalace knihovny v notebooku, knihovny patří do prostředí `env_python`")
                     for no, line in enumerate(text.splitlines(), 1) if PIP_MAGIC.match(line)]
    try:
        tree = ast.parse(LINE_MAGIC.sub("# %", text))
    except SyntaxError as e:
        return problems + [(e.lineno, "soubor nejde přečíst jako Python, Spark a tabulky se nezkontrolovaly")]
    problems += sorted({(n.lineno, SPARK) for n in ast.walk(tree) if uses_spark(n)})
    if silver:
        problems += sorted({(n.lineno, SOURCE.format(f"`{name}`")) for n in ast.walk(tree)
                            if (name := source_access(n))})
    for no, s, write in code_strings(tree):
        hits = [(m.start(), m.groups()) for rx in (TABLE, TABLE_PATH) for m in rx.finditer(s)]
        m = write and WRITE_TABLE.fullmatch(s)
        if m and m.group(1).lower() not in SCHEMAS and m.group(2).lower() not in FILE_EXT:
            hits.append((0, m.groups()))
        for pos, (schema, name) in hits:
            p = table_problem(schema, name.replace("{}", "x"))
            if p:
                problems.append((no + s[:pos].count("\n"), p))
    return problems

out = subprocess.run(["git", "diff", "-z", "--name-only", "--diff-filter=ACMR",
                      f"{os.environ['BASE']}...{os.environ['HEAD']}"],
                     capture_output=True, text=True, check=True).stdout
files = [f for f in out.split("\0") if f]

seen_items = set()
for path in files:
    if path.lower().endswith(DATA_EXT):
        findings.append((path, None, "datový soubor v repozitáři, data patří do lakehouse"))
    for part in path.split("/")[:-1]:
        m = ITEM_DIR.match(part)
        if m and part not in seen_items:
            seen_items.add(part)
            pattern, hint = ITEMS[m.group(2)]
            if not re.fullmatch(pattern, m.group(1)):
                findings.append((path, None, f"{m.group(2)} `{m.group(1)}` neodpovídá konvenci {hint}"))

    if not path.endswith(".Notebook/notebook-content.py"):
        continue
    text = open(path, encoding="utf-8").read()
    item = path.split("/")[-2].removesuffix(".Notebook")
    findings += [(path, no, p) for no, p in notebook_problems(text, item.startswith("nb_silver_"))]
    # Bronze, kap. 4: _run_id přichází z pipeline jako parametr notebooku.
    if item.startswith("nb_ingest_"):
        params = re.search(r"^# PARAMETERS CELL \*+\n(.*?)(?=^# (?:CELL|METADATA) \*+)", text, re.M | re.S)
        if not params or not re.search(r"^run_id\s*=", params.group(1), re.M):
            findings.append((path, None, "ingestový notebook nemá v buňce parametrů `run_id`"))

rows = ["### Standardy Fabricu", "",
        f"Zkontrolované změněné soubory: {len(files)}. Pravidla: [pojmenování]({STD}pojmenovani_tabulek.md), "
        f"[Bronze]({STD}bronze.md), [Silver]({STD}silver.md).", ""]
if not findings:
    rows.append("✅ Bez nálezů.")
else:
    rows += ["| Soubor | Řádek | Problém |", "| --- | --- | --- |"]
    for path, no, msg in findings:
        loc = f"file={prop(path)}" + (f",line={no}" if no else "")
        print(f"::{level} {loc},title=Standardy Fabricu::{msg.replace('%', '%25')}")
        cells = [c.replace("|", "\\|") for c in (path, msg)]
        rows.append(f"| `{cells[0]}` | {no or ''} | {('❌ ' if enforced else '⚠️ ') + cells[1]} |")
    if not enforced:
        rows += ["", "Jen varování, repozitář má `enforce-fabric-standards: false`."]

with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
    f.write("\n".join(rows) + "\n")

if findings and enforced:
    sys.exit(f"Porušení standardů Fabricu: {len(findings)}")
