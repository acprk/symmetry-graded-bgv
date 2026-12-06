#!/usr/bin/python3
"""Bootstrapping throughput = remaining capacity after bootstrapping / total time (bits per second),
per arm, from newexp/results.csv (last valid run of each arm). Also the ratio to BASELINE.
Usage: throughput_table.py results.csv"""
import csv
import sys
from collections import defaultdict

rows = defaultdict(dict)
with open(sys.argv[1], newline="") as f:
    for r in csv.DictReader(f):
        if r.get("valid", "True") != "True" or r.get("ok", "True") != "True":
            continue
        rows[(int(r["h"]), int(r["p"]), int(r["m"]), r["d"])][r["mode"]] = r

arms = ["BASELINE", "ORDER4", "ORDER6", "ORDER4_COMPOSED", "ORDER6_COMPOSED"]
print(f"{'h':>3} {'p':>6} {'d':>3} | " + " | ".join(f"{a:>24}" for a in arms) + " | best arm")
print("    cell: aftercap bits / tot s / bits per s (ratio to baseline)")
cnt = defaultdict(int)
for key in sorted(rows):
    v = rows[key]
    base = float(v["BASELINE"]["aftercap"]) / float(v["BASELINE"]["tot"])
    cells, best, bestv = [], None, 0.0
    for a in arms:
        if a not in v:
            cells.append(" " * 24)
            continue
        cap, tot = float(v[a]["aftercap"]), float(v[a]["tot"])
        thr = cap / tot
        if thr > bestv:
            best, bestv = a, thr
        cells.append(f"{cap:5.0f}/{tot:6.1f}/{thr:5.2f} ({thr/base:4.2f}x)")
    cnt[(key[0], best)] += 1
    print(f"{key[0]:>3} {key[1]:>6} {key[3]:>3} | " + " | ".join(f"{c:>24}" for c in cells) + f" | {best}")
print()
for k in sorted(cnt):
    print(f"h={k[0]}: best arm {k[1]} on {cnt[k]} set(s)")
