import os
import re
import sys

# Seznam od T7 (issue #9, úkol 3). Kontroluje se jen přítomnost nadpisu
# druhé úrovně v přesném znění, ne obsah sekce ani pořadí.
REQUIRED = [
    "Tým", "Architektura", "Zdroje dat", "Sběr dat a kapacita", "Tabulky",
    "Kvalita dat", "Provoz", "Přístupy a osobní údaje", "Business otázky",
    "Volby v rámci standardu", "Odchylky od standardu", "Předpoklady",
    "Kontrola", "Použití AI", "Milníky",
]
enforced = os.environ["ENFORCE_README"] == "true"
level = "error" if enforced else "warning"
rows = ["### Povinné sekce README", "",
        "Seznam sekcí: https://github.com/MrLogEN/4it433-git-guild/issues/9", ""]

if not os.path.isfile("README.md"):
    missing = REQUIRED
    print(f"::{level} title=README::V kořeni repozitáře chybí README.md.")
    rows.append(("❌" if enforced else "⚠️") + " V kořeni repozitáře chybí `README.md`.")
else:
    text = open("README.md", encoding="utf-8").read()
    text = re.sub(r"^(```|~~~).*?^\1", "", text, flags=re.M | re.S)  # bez bloků kódu
    found = {m.group(1).strip() for m in re.finditer(r"^##[ \t]+(.+?)[ \t#]*$", text, re.M)}
    missing = [s for s in REQUIRED if s not in found]
    rows += ["| Sekce | Výsledek |", "| --- | --- |"]
    for s in REQUIRED:
        ok = s not in missing
        rows.append(f"| `## {s}` | {'✅' if ok else ('❌ chybí' if enforced else '⚠️ chybí')} |")
    if missing:
        rows += ["", "Doplňte chybějící nadpisy přesně v tomto znění. Sekce bez obsahu může mít text „Zatím nevyplněno“."]
        print(f"::{level} file=README.md,title=README::Chybí sekce: {', '.join(missing)}")

with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as out:
    out.write("\n".join(rows) + "\n")

if missing and enforced:
    sys.exit(f"Chybějících povinných sekcí README: {len(missing)}")
