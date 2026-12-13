import glob
import os
import re
import subprocess
import sys

import yaml


def prop(v):  # escapování hodnot ve workflow commands
    return str(v).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A").replace(":", "%3A").replace(",", "%2C")


GOV = "https://github.com/MrLogEN/4it433-git-guild/blob/main/standards/governance.md"
# Klasifikace týmu: jeden YAML na tabulku (governance.md, sekce 1, pravidlo 8).
CLASSIFICATION_DIR = "docs/klasifikace"
CLASSES = ("personal", "internal", "public")
SUBTYPES = ("direct_identifier", "quasi_identifier")
METHODS = ("keep", "hash", "generalize", "derive", "drop")
NEEDS_TARGET = ("hash", "generalize", "derive")
SNAKE = re.compile(r"_?[a-z0-9]+(?:_[a-z0-9]+)*")  # technické sloupce začínají podtržítkem
# Bronze nechává názvy sloupců ze zdroje včetně diakritiky, jen malými písmeny a bez znaků, které nepovolí Delta.
DELTA_FORBIDDEN = re.compile(r"[ ,;{}()\n\t=]")
TABLE = re.compile(r"(?:bronze|silver)\.[a-z0-9]+(?:_[a-z0-9]+)*")

enforced = os.environ["ENFORCE_CLASSIFICATION"] == "true"
level = "error" if enforced else "warning"
findings = []  # (soubor, problém)


class DuplicateKeyLoader(yaml.SafeLoader):
    """SafeLoader, který si zapíše duplicitní klíče. PyYAML jinak tiše vezme poslední hodnotu."""

    def construct_mapping(self, node, deep=False):
        keys = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node, deep=True)
            try:
                if key in keys:
                    self.duplicates.append((key, key_node.start_mark.line + 1))
                keys.add(key)
            except TypeError:  # nehashovatelný klíč odmítne až SafeLoader
                pass
        return super().construct_mapping(node, deep)


def load_yaml(f):
    """(data, [(klíč, řádek)] duplicitních klíčů)"""
    loader = DuplicateKeyLoader(f)
    loader.duplicates = []
    try:
        return loader.get_single_data(), loader.duplicates
    finally:
        loader.dispose()


def check_column(col, seen, bronze):
    """Problémy jednoho sloupce podle governance.md, sekce 1."""
    if not isinstance(col, dict):
        return ["položka v `columns` není slovník"]
    name = col.get("name")
    if not isinstance(name, str) or not name:
        return ["sloupec nemá `name`"]
    out = []
    p = f"`{name}`: "
    if bronze:
        if name != name.lower() or DELTA_FORBIDDEN.search(name):
            out.append(p + "název sloupce Bronze má být ze zdroje, malými písmeny, zakázané znaky jako podtržítko")
    elif not SNAKE.fullmatch(name):
        out.append(p + "název sloupce není malými písmeny bez diakritiky (snake_case)")
    if name in seen:
        out.append(p + "sloupec je v souboru vícekrát")
    seen.add(name)

    cls, method, subtype = col.get("classification"), col.get("method"), col.get("subtype")
    if cls not in CLASSES:  # pravidlo 1 a 4
        out.append(p + f"chybí nebo neplatná třída `classification` (povolené: {', '.join(CLASSES)})")
    if method not in METHODS:
        out.append(p + f"chybí nebo neplatná metoda `method` (povolené: {', '.join(METHODS)})")

    if cls == "personal":
        if subtype not in SUBTYPES:  # pravidlo 5
            out.append(p + f"sloupec `personal` musí mít `subtype` ({' nebo '.join(SUBTYPES)})")
        if method == "keep":  # pravidlo 6
            out.append(p + "sloupec `personal` nesmí mít metodu `keep`")
    elif subtype is not None and cls in CLASSES:
        out.append(p + f"`subtype` se uvádí jen u `personal`, ne u `{cls}`")

    target, domain = col.get("target"), col.get("domain")
    if method in NEEDS_TARGET and not target:
        out.append(p + f"metoda `{method}` vyžaduje `target`")
    for key, value in (("target", target), ("domain", domain)):
        if value is not None and not isinstance(value, str):
            out.append(p + f"`{key}` musí být text, ne `{value}`")
    target = target if isinstance(target, str) else None
    domain = domain if isinstance(domain, str) else None
    if target and not SNAKE.fullmatch(target):
        out.append(p + f"`target` `{target}` není malými písmeny (snake_case)")
    if method == "hash":
        if not domain:
            out.append(p + "metoda `hash` vyžaduje `domain`")
        elif target and target != f"{domain}_key":
            out.append(p + f"u `hash` má být `target` `{domain}_key` (`domain` + `_key`)")
    elif domain is not None and method in METHODS:
        out.append(p + "`domain` se uvádí jen u metody `hash`")
    return out


def check_file(path):
    try:
        with open(path, encoding="utf-8") as f:
            data, duplicates = load_yaml(f)
    except yaml.YAMLError as e:
        mark = getattr(e, "problem_mark", None)
        where = f" (řádek {mark.line + 1})" if mark else ""
        return [f"soubor není platný YAML{where}"]
    if not isinstance(data, dict):
        return ["soubor nemá na nejvyšší úrovni klíče `table` a `columns`"]
    out = [f"klíč `{key}` je uvedený vícekrát (řádek {line}), platila by jen poslední hodnota"
           for key, line in duplicates]
    table = data.get("table")
    if not isinstance(table, str) or not TABLE.fullmatch(table):
        out.append("`table` chybí nebo není ve tvaru `bronze.<tabulka>`")
    columns = data.get("columns")
    if not isinstance(columns, list) or not columns:
        out.append("`columns` chybí nebo je prázdné")
        return out
    seen = set()
    bronze = isinstance(table, str) and table.startswith("bronze.")
    for col in columns:
        out += check_column(col, seen, bronze)
    return out


def changed_files():
    """Jako lint a standardy Fabricu: v PR jen soubory, které PR přidal nebo změnil."""
    base, head = os.environ.get("BASE"), os.environ.get("HEAD")
    pattern = f"{CLASSIFICATION_DIR}/*.y*ml"
    if not (base and head):
        return sorted(glob.glob(pattern))
    out = subprocess.run(["git", "diff", "-z", "--name-only", "--diff-filter=ACMR", f"{base}...{head}",
                          "--", f"{CLASSIFICATION_DIR}/*.yml", f"{CLASSIFICATION_DIR}/*.yaml"],
                         capture_output=True, text=True, check=True).stdout
    return [f for f in out.split("\0") if f]


files = changed_files()
for path in files:
    findings += [(path, msg) for msg in check_file(path)]

rows = ["### Klasifikace sloupců", "",
        f"Zkontrolované změněné soubory v `{CLASSIFICATION_DIR}/`: {len(files)}. "
        f"Pravidla: [governance, sekce 1]({GOV}#1-klasifikace-sloupců).", ""]
if not files:
    rows.append("⏭️ PR nemění žádný klasifikační soubor.")
elif not findings:
    rows.append("✅ Bez nálezů.")
else:
    rows += ["| Soubor | Problém |", "| --- | --- |"]
    for path, msg in findings:
        print(f"::{level} file={prop(path)},title=Klasifikace sloupců::{msg.replace('%', '%25')}")
        cells = [c.replace("|", "\\|") for c in (path, msg)]
        rows.append(f"| `{cells[0]}` | {('❌ ' if enforced else '⚠️ ') + cells[1]} |")
    if not enforced:
        rows += ["", "Jen varování, repozitář má `enforce-classification: false`."]

summary = os.environ.get("GITHUB_STEP_SUMMARY")
if summary:
    with open(summary, "a", encoding="utf-8") as f:
        f.write("\n".join(rows) + "\n")
else:
    print("\n".join(rows))

if findings and enforced:
    sys.exit(f"Porušení pravidel klasifikace: {len(findings)}")
