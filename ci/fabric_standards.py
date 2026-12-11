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
# bronze.x, silver.x, meta.x a cesty Tables/<schéma>/<tabulka>. Části f-stringů ({…}) se přeskočí.
TABLE = re.compile(r"(?<![\w.])(bronze|silver|meta)\.(\w+)(?![{\w])")
TABLE_PATH = re.compile(r"Tables/(\w+)/(\w+)(?![{\w])")
# Bronze (zásady, bod 5) a Silver (Notebook a běh): Python notebook bez Sparku.
SPARK_META = re.compile(r'^# META\s+"(?:name|language_group)":\s*"synapse_pyspark"')
SPARK_MAGIC = re.compile(r"^(?:# MAGIC\s+)?%%(?:sql|pyspark|spark|sparkr)\b")
SPARK_CODE = re.compile(r"^\s*(?:import|from)\s+pyspark\b|\bspark\.(?:read|sql|table|createDataFrame|catalog)\b")

enforced = os.environ["ENFORCE_FABRIC"] == "true"
level = "error" if enforced else "warning"
findings = []  # (soubor, řádek, problém)

def table_problem(schema, name):
    if schema not in SCHEMAS:
        return f"schéma `{schema}` není povolené, jen {', '.join(SCHEMAS)}"
    if not re.fullmatch(SNAKE, name):
        return f"`{schema}.{name}` není snake_case malými písmeny bez diakritiky"
    if re.match(r"(bronze|silver|meta)_", name):
        return f"`{schema}.{name}` opakuje prefix vrstvy, vrstvu určuje schéma"
    return None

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
    for no, line in enumerate(text.splitlines(), 1):
        if SPARK_META.match(line) or SPARK_MAGIC.match(line):
            findings.append((path, no, "notebook používá Spark, povolený je jen Python notebook"))
        elif not line.lstrip().startswith("#"):
            if SPARK_CODE.search(line):
                findings.append((path, no, "notebook používá Spark, povolený je jen Python notebook"))
        for rx in (TABLE, TABLE_PATH):
            for t in rx.finditer(line):
                p = table_problem(*t.groups())
                if p:
                    findings.append((path, no, p))
    # Bronze, kap. 4: _run_id přichází z pipeline jako parametr notebooku.
    item = path.split("/")[-2].removesuffix(".Notebook")
    if item.startswith("nb_ingest_"):
        params = re.search(r"^# PARAMETERS CELL \*+\n(.*?)(?=^# (?:CELL|METADATA) \*+)", text, re.M | re.S)
        if not params or not re.search(r"^run_id\s*=", params.group(1), re.M):
            findings.append((path, None, "ingestový notebook nemá v buňce parametrů `run_id`"))

rows = ["### Standardy Fabricu", "",
        f"Zkontrolované změněné soubory: {len(files)}. Pravidla: [pojmenování]({STD}pojmenovani_tabulek.md), "
        f"[Bronze]({STD}bronze/bronze-v1.md), [Silver]({STD}silver.md).", ""]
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
        rows += ["", "Zatím jen varování, kontrola PR neblokuje."]

with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
    f.write("\n".join(rows) + "\n")

if findings and enforced:
    sys.exit(f"Porušení standardů Fabricu: {len(findings)}")
