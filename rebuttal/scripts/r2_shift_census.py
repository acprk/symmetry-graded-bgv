#!/usr/bin/python3
"""Real-scale census for the odd filter (r=2): norm forms in the pencil
Gamma + c*(Q-u), c in F_p^*, for the direct coset (u=0) and for constant shifts u.

    P_A(x) = x*Q(x^2) = u*x + x*(Q(x^2)-u)      (the shift is free online)

Norm criterion (Lemma normcrit): d | deg(h)*mult(h) for every irreducible h | F.

Usage: r2_shift_census.py p A B box|hex d1,d2,... nshift cmax
"""
import sys
import time
from math import gamma
from flint import nmod_poly


def interp(xs, ys, p):
    full = [1]
    for x in xs:
        nxt = [0] * (len(full) + 1)
        for i, c in enumerate(full):
            nxt[i + 1] = (nxt[i + 1] + c) % p
            nxt[i] = (nxt[i] - c * x) % p
        full = nxt
    res = [0] * len(xs)
    for xi, yi in zip(xs, ys):
        q = [0] * (len(full) - 1)
        carry = 0
        for k in range(len(full) - 1, 0, -1):
            carry = (full[k] + carry * xi) % p
            q[k - 1] = carry
        den = 0
        for k in range(len(q) - 1, -1, -1):
            den = (den * xi + q[k]) % p
        s = yi * pow(den, -1, p) % p
        if s:
            for k, c in enumerate(q):
                res[k] = (res[k] + s * c) % p
    return res


def pi_density(d, npad):
    k = npad // d
    v = 1.0
    for i in range(k):
        v *= (1.0 / d + i) / (i + 1)
    return v


def main():
    p, A, B = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    region = sys.argv[4]
    ds = [int(t) for t in sys.argv[5].split(",")]
    nshift, cmax = int(sys.argv[6]), int(sys.argv[7])

    pts = {}
    for eta in range(-B, B + 1):
        for lam in range(-B, B + 1):
            if region == "hex" and abs(eta + lam) > B:
                continue
            x = (eta * A + lam) % p
            assert x not in pts, "radix not injective on the region"
            pts[x] = lam % p
    qv = {}
    for x, lam in pts.items():
        if x == 0:
            continue
        y = x * x % p
        v = lam * pow(x, -1, p) % p
        assert qv.get(y, v) == v, "odd structure does not close"
        qv[y] = v
    supp = sorted(qv)
    n = len(supp)
    Q = interp(supp, [qv[y] for y in supp], p)
    print(f"p={p} A={A} B={B} region={region}: |S|={len(pts)}, folded n={n}, deg Q={max(i for i,c in enumerate(Q) if c)}")

    vals = set(qv.values())
    shifts = [0]
    u = 2
    while len(shifts) < 1 + nshift:
        if u not in vals:
            shifts.append(u)
        u += 1
    print("values of Q on the folded support hit", len(vals), "residues; shifts used:", shifts, flush=True)

    Qp = nmod_poly(Q, p)
    suppset = set(supp)
    for d in ds:
        npad = d * ((n + d - 1) // d)
        dens = pi_density(d, npad)
        print(f"\n d={d}: n'={npad}, Pi_d(n')={dens:.5f}, expected norm forms over c<={cmax}: {dens*cmax:.1f}")
        for u in shifts:
            Qu = Qp - nmod_poly([u], p)
            roots_on_supp = sum(1 for y in supp if int(Qu(y)) == 0)
            G = nmod_poly([1], p)
            for y in supp:
                G *= nmod_poly([(-y) % p, 1], p)
            z, added = 0, 0
            while added < npad - n:
                if z not in suppset and int(Qu(z)) != 0:
                    G *= nmod_poly([(-z) % p, 1], p)
                    added += 1
                z += 1
            t0 = time.time()
            cnt, first = 0, None
            for c in range(1, cmax + 1):
                F = G + Qu * c
                _, facs = F.factor()
                if all((h.degree() * mu) % d == 0 for h, mu in facs):
                    cnt += 1
                    if first is None:
                        first = c
            tag = "direct coset" if u == 0 else "shifted"
            print(f"   u={u:<4d} ({tag}): roots of Q-u on support={roots_on_supp:3d}  "
                  f"norm forms={cnt:4d}  first c={first}  [{time.time()-t0:.0f}s]", flush=True)


if __name__ == "__main__":
    main()
