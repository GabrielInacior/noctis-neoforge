"""Eye ledger (owner's rule, 19/12/2026): a person looks at each texture next to its vanilla counterpart and writes OK, weak or bad here.

    python tools/tex7_ledger.py KIND EYE "note" WHEN name [name ...]       KIND item|block, EYE OK|weak|bad
    python tools/tex7_ledger.py --show [REGEX]

docs/EYE_LEDGER.csv has the columns kind,name,eye,note,when (a later row for the same texture replaces the earlier one).  tools/compare.py reads it:
weak and bad keep a texture on the FAIL list even when the metric passes, and the report counts what was looked at and what was not.
"""
import csv
import re
import sys
from pathlib import Path

F = Path(__file__).resolve().parents[1] / "docs/EYE_LEDGER.csv"


def rows():
    return list(csv.DictReader(open(F, encoding="utf8"))) if F.exists() else []


def add(kind, eye, note, when, names):
    assert eye in ("OK", "weak", "bad") and kind in ("item", "block")
    cur = {(r["kind"], r["name"]): r for r in rows()}
    for n in names:
        cur[(kind, n)] = dict(kind=kind, name=n, eye=eye, note=note, when=when)
    with open(F, "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=["kind", "name", "eye", "note", "when"])
        w.writeheader()
        for k in sorted(cur):
            w.writerow(cur[k])


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "--show":
        for r in rows():
            if len(a) < 2 or re.search(a[1], r["name"]):
                print(r["kind"], r["name"], r["eye"], r["note"], r["when"])
    else:
        add(a[0], a[1], a[2], a[3], a[4:])
