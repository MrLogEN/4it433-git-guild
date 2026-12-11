import json
import os
import sys

def prop(v):  # escapování hodnot ve workflow commands
    return str(v).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A").replace(":", "%3A").replace(",", "%2C")

root = os.getcwd() + os.sep
errors = json.load(open("ruff.json"))
rows = ["### Lint (ruff)", "", f"Zkontrolované změněné soubory: {os.environ['FILE_COUNT']}", ""]
if not errors:
    rows.append("✅ Bez chyb.")
else:
    rows += ["| Soubor | Řádek | Pravidlo | Popis |", "| --- | --- | --- | --- |"]
    for e in errors:
        path = e["filename"].removeprefix(root)
        row, code = e["location"]["row"], e["code"] or "syntax"
        msg = e["message"].replace("%", "%25").replace("\n", "%0A")
        print(f"::error file={prop(path)},line={row},col={e['location']['column']},title=Ruff {code}::{msg}")
        cells = [c.replace("|", "\\|").replace("\n", " ") for c in (path, code, e["message"])]
        rows.append(f"| `{cells[0]}` | {row} | {cells[1]} | {cells[2]} |")

with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as out:
    out.write("\n".join(rows) + "\n")

if errors:
    sys.exit(f"Chyb v lintu: {len(errors)}")
