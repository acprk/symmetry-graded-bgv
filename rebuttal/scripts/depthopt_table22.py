#!/usr/bin/python3
"""Summarise rebuttal_ec27/logs/e2e_depthopt for the rings measured in one session with the
corrected code (sets 14-28 of run_depthopt3.sh, and 29-31 of run_depthopt.sh/run_depthopt2.sh).

Per ring: baseline (ref), scalar filter alone (ORDER4/ORDER6 ref), composed with the Horner chain
of the submission (opt0) and with the binary recursion (opt1).  Throughput = capacity after
bootstrapping / total time, relative to the baseline of the same session.  Where both orders
were run, each of "filter only", "submitted", "corrected" takes the order of better throughput.

Usage: depthopt_table22.py logdir [--tex]
"""
import glob
import os
import re
import sys

T = re.compile(r"time for linear1 = ([\d.]+), linear2 = ([\d.]+), extract = ([\d.]+), total = ([\d.]+)")
B = re.compile(r"bits for linear1 = ([\d.]+), linear2 = ([\d.]+), extract = ([\d.]+), min cap = ([\d.]+), after cap = ([\d.]+)")
N = re.compile(r"set(\d+)_p(\d+)_h(\d+)_(BASELINE|ORDER4|ORDER6|ORDER4_COMPOSED|ORDER6_COMPOSED)_(ref|opt0|opt1)\.log")


def load(logdir):
    runs = {}
    for path in sorted(glob.glob(os.path.join(logdir, "set*.log"))):
        m = N.match(os.path.basename(path))
        if not m:
            continue
        idx, p, h, mode, tag = int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(4), m.group(5)
        txt = open(path, errors="replace").read()
        t, b = T.findall(txt), B.findall(txt)
        # a run taken over from the old queue has its WALL line but no exit line
        bad_exit = re.search(r"exit=[1-9]", txt) is not None
        ok = "everything ok" in txt and "WALL=" in txt and not bad_exit
        deg = re.search(r"COMPOSED_EVAL active: order=(\d+) degC=(\d+) d=(\d+)", txt)
        if not t or not b:
            runs[(idx, mode, tag)] = dict(ok=False, missing=True, p=p, h=h)
            continue
        runs[(idx, mode, tag)] = dict(
            p=p, h=h, ok=ok, missing=False,
            ext_s=float(t[-1][2]), tot=float(t[-1][3]), cap=float(b[-1][2]), after=float(b[-1][4]),
            degC=int(deg.group(2)) if deg else None, d=int(deg.group(3)) if deg else None)
    return runs


def thr(r, base):
    return (r["after"] / r["tot"]) / (base["after"] / base["tot"])


def main():
    logdir = sys.argv[1]
    tex = "--tex" in sys.argv
    runs = load(logdir)
    idxs = sorted({k[0] for k in runs})
    rows = []
    for idx in idxs:
        base = runs.get((idx, "BASELINE", "ref"))
        if not base or base.get("missing"):
            print(f"set {idx}: no baseline in this session, skipped")
            continue
        best = {}
        notes = []
        for kind, modes, tag in (("filter", ("ORDER4", "ORDER6"), "ref"),
                                 ("sub", ("ORDER4_COMPOSED", "ORDER6_COMPOSED"), "opt0"),
                                 ("cor", ("ORDER4_COMPOSED", "ORDER6_COMPOSED"), "opt1")):
            cand = []
            for mode in modes:
                r = runs.get((idx, mode, tag))
                if r is None:
                    continue
                if r.get("missing") or not r["ok"]:
                    notes.append(f"{mode}/{tag} FAILED")
                    continue
                cand.append((thr(r, base), mode, r))
            best[kind] = max(cand, key=lambda c: c[0]) if cand else None
        if not best["filter"] or not best["cor"]:
            print(f"set {idx} p={base['p']}: incomplete {notes}")
            continue
        if not best["sub"]:   # submitted code not re-run in this session (run_depthopt4.sh)
            nan = float("nan")
            best["sub"] = (nan, "-", dict(cap=nan, after=nan, tot=nan))
        if not base["ok"]:
            notes.append("BASELINE not ok")
        rows.append((idx, base, best, notes))

    if not tex:
        print(f"{'set':>3} {'h':>3} {'p':>6} {'d':>3} {'degC':>5} | ext bits base/sub/cor | after base/sub/cor | "
              f"total s base/sub/cor | thr filt/sub/cor | orders | notes")
    for idx, base, best, notes in rows:
        f, s, c = best["filter"], best["sub"], best["cor"]
        d, degC = c[2]["d"], c[2]["degC"]
        if tex:
            print(f"$({base['p']},{base['h']})$ & ${d}$ & ${degC}$ & "
                  f"${base['cap']:.0f}$ / ${s[2]['cap']:.0f}$ / ${c[2]['cap']:.0f}$ & "
                  f"${base['after']:.0f}$ / ${s[2]['after']:.0f}$ / ${c[2]['after']:.0f}$ & "
                  f"${base['tot']:.1f}$ / ${s[2]['tot']:.1f}$ / ${c[2]['tot']:.1f}$ & "
                  f"${f[0]:.2f}$ / ${s[0]:.2f}$ / ${c[0]:.2f}$\\\\")
        else:
            print(f"{idx:>3} {base['h']:>3} {base['p']:>6} {d!s:>3} {degC!s:>5} | "
                  f"{base['cap']:5.0f}/{s[2]['cap']:5.0f}/{c[2]['cap']:5.0f} | "
                  f"{base['after']:5.0f}/{s[2]['after']:5.0f}/{c[2]['after']:5.0f} | "
                  f"{base['tot']:6.1f}/{s[2]['tot']:6.1f}/{c[2]['tot']:6.1f} | "
                  f"{f[0]:.2f}/{s[0]:.2f}/{c[0]:.2f} | {f[1]},{s[1]},{c[1]} | {';'.join(notes)}")
    if rows and not tex:
        wins = sum(1 for _, _, b, _ in rows if b["cor"][0] >= b["filter"][0])
        ex = [r[1]["cap"] for r in rows]
        dx = [r[2]["cor"][2]["cap"] - r[1]["cap"] for r in rows]
        rx = [r[2]["cor"][2]["cap"] / r[1]["cap"] for r in rows]
        print(f"rings: {len(rows)}; corrected composed >= filter only on {wins}; "
              f"excess bits {min(dx):.0f}..{max(dx):.0f}; ratio {min(rx):.2f}..{max(rx):.2f}")


if __name__ == "__main__":
    main()
