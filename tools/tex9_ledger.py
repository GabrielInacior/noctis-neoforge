"""Round nine helper: write eye verdicts into docs/EYE_LEDGER.csv (replaces an existing row for the same kind and name, appends otherwise).

    python tools/tex9_ledger.py KIND EYE "note" name [name ...]        KIND block|item, EYE OK|weak|bad
"""
import csv
import sys
from pathlib import Path

LEDGER = Path(__file__).resolve().parents[1] / "docs/EYE_LEDGER.csv"
WHEN = "2026-12-19"


def put(kind, eye, note, names):
    with open(LEDGER, newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    head, body = rows[0], rows[1:]
    idx = {(r[0], r[1]): i for i, r in enumerate(body)}
    for n in names:
        row = [kind, n, eye, note, WHEN]
        if (kind, n) in idx:
            body[idx[(kind, n)]] = row
        else:
            body.append(row)
            idx[(kind, n)] = len(body) - 1
    with open(LEDGER, "w", newline="", encoding="utf-8") as f:
        csv.writer(f, lineterminator="\n").writerows([head] + body)


if __name__ == "__main__":
    kind, eye, note, *names = sys.argv[1:]
    put(kind, eye, note, names)
    print(len(names), "rows ->", eye)
