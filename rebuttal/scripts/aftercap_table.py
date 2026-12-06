#!/usr/bin/python3
"""Remaining capacity after bootstrapping (column `aftercap` of newexp/results.csv), baseline vs. the
other arms, per (p, m, h). Read-only; prints a table. Usage: aftercap_table.py results.csv"""
import csv
import sys
from collections import defaultdict

rows = defaultdict(dict)
with open(sys.argv[1], newline="") as f:
    for r in csv.DictReader(f):
        if r.get("valid", "True") != "True" or r.get("ok", "True") != "True":
            continue
        key = (int(r["h"]), int(r["p"]), int(r["m"]), r["d"])
        rows[key].setdefault(r["mode"], []).append(r)

modes = sorted({m for v in rows.values() for m in v})
print("modes:", modes)
print(f"{'h':>3} {'p':>6} {'m':>6} {'d':>3} | " + " | ".join(f"{m:>22}" for m in modes))
print("    (each cell: capdrop / aftercap / ext s / tot s, last valid run)")
for key in sorted(rows):
    cells = []
    for m in modes:
        if m in rows[key]:
            r = rows[key][m][-1]
            cells.append(f"{float(r['capdrop']):5.0f}/{float(r['aftercap']):5.0f}/{float(r['ext']):6.1f}/{float(r['tot']):6.1f}")
        else:
            cells.append(" " * 22)
    print(f"{key[0]:>3} {key[1]:>6} {key[2]:>6} {key[3]:>3} | " + " | ".join(f"{c:>22}" for c in cells))
