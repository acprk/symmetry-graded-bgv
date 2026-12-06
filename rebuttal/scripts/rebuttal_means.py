#!/usr/bin/python3
"""Aggregate the bench_m16 rebuttal logs: per (ring, order, arm) at the quoted kappa, list every
run (multiplications, seconds, capacity bits, verify) and print mean seconds and the spread.

Usage: rebuttal_means.py log1 [log2 ...]
"""
import re
import sys
from collections import defaultdict

QUOTED = {  # (p, ordr) -> kappa quoted in the rebuttal
    (65537, 4): 6, (8191, 6): 6, (2521, 4): 6, (13457, 4): 6,
    (8101, 4): 9, (14401, 4): 9, (2917, 4): 9,
    (8191, 1): 6, (8191, 2): 6, (65537, 1): 6, (65537, 2): 6,
}
G2_R6_KAPPA = 4  # the hexagon r=6 row of the order table (label G2-r6*)

HDR = re.compile(r"^#+ (\S+) :: m=(\d+) p=(\d+) .* sup=(\w+) ordr=(\d+)")
ROW = re.compile(r"^(RESULT|ORBIT|CORRN0|CORRN|CORRA0|CORRA)\s+(\d+)\s+([\d.]+)\s+(\d+)\s+(\d+)\s+(\w+)")


def main():
    runs = defaultdict(list)
    bad = []
    for path in sys.argv[1:]:
        key = None
        with open(path, errors="replace") as f:
            for line in f:
                m = HDR.match(line)
                if m:
                    label, p, sup, r = m.group(1), int(m.group(3)), m.group(4), int(m.group(5))
                    key = (p, r, sup, label)
                    continue
                m = ROW.match(line)
                if not m or key is None:
                    continue
                arm, kap, t, mults, cap, ver = m.group(1), int(m.group(2)), float(m.group(3)), \
                    int(m.group(4)), int(m.group(5)), m.group(6)
                p, r, sup, label = key
                want = G2_R6_KAPPA if label.startswith("G2-r6") else QUOTED.get((p, r))
                if ver != "CORRECT":
                    bad.append((path.rsplit("/", 1)[-1], label, arm, kap, ver))
                if arm == "RESULT" or kap != want:
                    continue
                runs[(p, r, sup, arm)].append((t, mults, cap, ver))
    order = ["ORBIT", "CORRN0", "CORRN", "CORRA0", "CORRA"]
    for (p, r, sup) in sorted({k[:3] for k in runs}):
        print(f"\np={p} r={r} support={sup}")
        base = None
        for arm in order:
            rs = runs.get((p, r, sup, arm))
            if not rs:
                continue
            ts = [x[0] for x in rs]
            mu = sum(ts) / len(ts)
            mults = sorted({x[1] for x in rs})
            caps = sorted({x[2] for x in rs})
            ok = all(x[3] == "CORRECT" for x in rs)
            if arm == "ORBIT":
                base = mu
            ratio = f"  x{mu / base:.2f}" if base else ""
            print(f"  {arm:7s} n={len(rs)} mults={mults} mean={mu:6.2f}s "
                  f"[{min(ts):.1f}-{max(ts):.1f}] cap={caps} ok={ok}{ratio}")
    print("\nrows not CORRECT:", bad if bad else "none")


if __name__ == "__main__":
    main()
