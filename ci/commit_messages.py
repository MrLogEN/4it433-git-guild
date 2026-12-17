import json
import os
import re
import sys

AREAS = "ingest|bronze|silver|dq|gov|explore|sablony|ci|infra|docs|milnik"
FORMAT = re.compile(rf"^({AREAS})(\([a-z0-9_-]+\))?!?: \S")
SKIP = ("Merge ", 'Revert "')
MAX_LEN = 72

def problem(line):
    if line.startswith(SKIP):
        return None
    if not FORMAT.match(line):
        return "neodpovídá formátu oblast(předmět)!: popis"
    if len(line) > MAX_LEN:
        return f"příliš dlouhá ({len(line)} znaků, max {MAX_LEN})"
    if line.endswith("."):
        return "tečka na konci"
    popis = line.split(": ", 1)[1]
    if popis[0].isupper():
        return "popis začíná velkým písmenem"
    return None

# Název PR jde opravit kdykoli, commity v dev už ne. Proto má každý svůj přepínač.
title_enforced = os.environ["ENFORCE_TITLE"] == "true"
commits_enforced = os.environ["ENFORCE_COMMITS"] == "true"
# Při pushi do dev žádný PR není, kontrolují se jen commity.
is_pr = os.environ["GITHUB_EVENT_NAME"] == "pull_request"
items = [("název PR", os.environ["PR_TITLE"], title_enforced)] if is_pr else []
with open("commits.jsonl") as f:
    items += [(c["sha"], c["msg"], commits_enforced) for c in map(json.loads, f)]

blocking = 0
rows = ["### Zprávy commitů", "",
        "Konvence: https://github.com/MrLogEN/4it433-git-guild/blob/main/standards/commit.md", "",
        "| Commit | Zpráva | Výsledek |", "| --- | --- | --- |"]

for ref, msg, enforced in items:
    p = problem(msg)
    if p:
        blocking += enforced
        print(f"::{'error' if enforced else 'warning'}::{ref}: {p} – {msg}")
    result = "přeskočeno" if msg.startswith(SKIP) else (("❌ " if enforced else "⚠️ ") + p if p else "✅")
    safe_msg = msg.replace("|", "\\|")
    rows.append(f"| {ref} | {safe_msg} | {result} |")

with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
    f.write("\n".join(rows) + "\n")

if blocking:
    sys.exit(f"Blokujících zpráv mimo konvenci: {blocking}")
