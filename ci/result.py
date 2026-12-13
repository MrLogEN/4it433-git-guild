import json
import os
import sys

names = {
    "secrets": "Tajné klíče (gitleaks)",
    "lint": "Lint (ruff)",
    "commit-messages": "Zprávy commitů (konvence)",
    "source-branch": "Zdrojová větev PR do main",
    "readme-sections": "Povinné sekce README",
    "fabric-standards": "Standardy Fabricu",
    "classification": "Klasifikace sloupců",
}
labels = {"success": "✅ prošla", "failure": "❌ selhala", "cancelled": "⚠️ zrušena", "skipped": "⏭️ netýká se"}

needs = json.loads(os.environ["NEEDS"])
failed = [names[job] for job, n in needs.items() if n["result"] in ("failure", "cancelled")]
rows = ["### Výsledek kontrol guildy", "", "| Kontrola | Výsledek |", "| --- | --- |"]
rows += [f"| {names[job]} | {labels.get(n['result'], n['result'])} |" for job, n in needs.items()]
rows += ["", f"❌ Neprošlo: {', '.join(failed)}. Podrobnosti jsou v souhrnu dané kontroly." if failed else "✅ Všechny kontroly prošly."]

with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as out:
    out.write("\n".join(rows) + "\n")
with open(os.environ["GITHUB_OUTPUT"], "a") as out:
    out.write(f"failed={', '.join(failed)}\n")

if failed:
    print(f"::error title=Výsledek::Neprošlo: {', '.join(failed)}")
    sys.exit(1)
