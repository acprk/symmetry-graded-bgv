#!/usr/bin/python3
"""Summarise rebuttal_ec27/logs/e2e_depthopt: per ring, composed arm with the Horner giant-step
chain (opt0, the submitted evaluation) and with binary splitting (opt1).
Usage: depthopt_table.py logdir"""
import glob
import os
import re
import sys

T = re.compile(r"time for linear1 = ([\d.]+), linear2 = ([\d.]+), extract = ([\d.]+), total = ([\d.]+)")
B = re.compile(r"bits for linear1 = ([\d.]+), linear2 = ([\d.]+), extract = ([\d.]+), min cap = ([\d.]+), after cap = ([\d.]+)")
runs = {}
for path in sorted(glob.glob(os.path.join(sys.argv[1], "set*_opt*.log"))):
    name = os.path.basename(path)
    m = re.match(r"set(\d+)_p(\d+)_h(\d+)_(\w+)_opt(\d)\.log", name)
    idx, p, h, mode, opt = int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(4), int(m.group(5))
    txt = open(path, errors="replace").read()
    t, b = T.findall(txt), B.findall(txt)
    ok = "everything ok" in txt and re.search(r"exit=0 ", txt) is not None
    deg = re.search(r"COMPOSED_EVAL active: order=(\d+) degC=(\d+) d=(\d+)", txt)
    act = "DEPTHOPT active" in txt
    if not t or not b:
        runs[(h, p, opt)] = None
        print(f"{name}: no measurement lines (ok={ok})")
        continue
    runs[(h, p, opt)] = dict(ext=float(t[-1][2]), tot=float(t[-1][3]), cap=float(b[-1][2]),
                             after=float(b[-1][4]), ok=ok, degC=int(deg.group(2)) if deg else -1,
                             d=int(deg.group(3)) if deg else -1, act=act)
print(f"{'h':>3} {'p':>6} {'d':>3} {'degC':>5} | {'extract bits 0/1':>18} | {'after cap 0/1':>16} | "
      f"{'extract s 0/1':>15} | {'total s 0/1':>15} | ok flag")
for (h, p) in sorted({k[:2] for k in runs}):
    a, c = runs.get((h, p, 0)), runs.get((h, p, 1))
    if not a or not c:
        continue
    print(f"{h:>3} {p:>6} {a['d']:>3} {a['degC']:>5} | {a['cap']:8.1f}/{c['cap']:8.1f} | "
          f"{a['after']:7.1f}/{c['after']:7.1f} | {a['ext']:6.1f}/{c['ext']:6.1f} | "
          f"{a['tot']:6.1f}/{c['tot']:6.1f} | {a['ok']}/{c['ok']} act={a['act']}/{c['act']}")
