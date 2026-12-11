import json
import os
import sys

def prop(v):  # escapování hodnot ve workflow commands
    return str(v).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A").replace(":", "%3A").replace(",", "%2C")

findings = json.load(open("gitleaks.json"))
rows = ["### Tajné klíče (gitleaks)", "", f"Rozsah: {os.environ['SCOPE']}", ""]
if not findings:
    rows.append("✅ Nic nenalezeno.")
else:
    rows += ["| Soubor | Řádek | Pravidlo | Commit | Fingerprint pro `.gitleaksignore` |", "| --- | --- | --- | --- | --- |"]
    for f in findings:
        sha = f["Commit"][:7]
        msg = f"{f['Description']} ({f['RuleID']}) v commitu {sha}".replace("%", "%25").replace("\n", "%0A")
        print(f"::error file={prop(f['File'])},line={f['StartLine']},title=Tajný klíč::{msg}")
        file_cell = f["File"].replace("|", "\\|")
        fp_cell = f["Fingerprint"].replace("|", "\\|")
        rows.append(f"| `{file_cell}` | {f['StartLine']} | {f['RuleID']} | {sha} | `{fp_cell}` |")
    rows += ["", "Klíč odstraňte a zneplatněte. V historii Gitu zůstává i po smazání ze souboru."]

with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as out:
    out.write("\n".join(rows) + "\n")

if findings:
    sys.exit(f"Nalezených tajných klíčů: {len(findings)}")
