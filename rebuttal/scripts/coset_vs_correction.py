#!/usr/bin/python3
"""Offline comparison on the folded Q (order-r filter, box support):
  (A) coset:       F = Gamma + c*Q, c in F_p^*            -- relaxed norm criterion
  (B) correction:  Q - g = a*H, g sparse power-of-two     -- relaxed criterion on H,
                   deg H = d*floor(deg Q/d), a = remaining factors (ZZX+26 shape)
  (Z) correction with the strict target of ZZX+26 Def. 1: exactly k distinct degree-d factors

Usage: coset_vs_correction.py p A B r d ntrials seed
"""
import random
import sys
import time
from flint import nmod_poly

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from r2_shift_census import interp, pi_density  # noqa: E402


def main():
    p, A, B, r, d = (int(v) for v in sys.argv[1:6])
    ntr, seed = int(sys.argv[6]), int(sys.argv[7])
    random.seed(seed)
    c1 = pow((1 - A * A) % p, -1, p) if r >= 3 else 0
    pts = {}
    for eta in range(-B, B + 1):
        for lam in range(-B, B + 1):
            x = (eta * A + lam) % p
            assert x not in pts
            pts[x] = lam % p
    qv = {}
    for x, lam in pts.items():
        if x == 0:
            continue
        y = pow(x, r, p)
        v = (lam - c1 * x) * pow(pow(x, r - 1, p), -1, p) % p
        assert qv.get(y, v) == v, "order-r structure does not close on the box"
        qv[y] = v
    supp = sorted(qv)
    n = len(supp)
    Q = interp(supp, [qv[y] for y in supp], p)
    degQ = max(i for i, c in enumerate(Q) if c)
    Qp = nmod_poly(Q, p)
    npad = d * ((n + d - 1) // d)
    print(f"p={p} A={A} B={B} r={r} d={d}: n={n}, deg Q={degQ}, n'={npad}, Pi_d(n')={pi_density(d, npad):.5f}", flush=True)

    # (A) coset
    G = nmod_poly([1], p)
    for y in supp:
        G *= nmod_poly([(-y) % p, 1], p)
    z, added, sset = 0, 0, set(supp)
    while added < npad - n:
        if z not in sset and int(Qp(z)) != 0:
            G *= nmod_poly([(-z) % p, 1], p)
            added += 1
        z += 1
    t0 = time.time()
    hitA, firstA = 0, None
    ntrA = min(ntr, p - 1)          # the pencil has only p-1 distinct members
    for c in range(1, ntrA + 1):
        _, facs = (G + Qp * c).factor()
        if all((h.degree() * mu) % d == 0 for h, mu in facs):
            hitA += 1
            firstA = firstA or c
    print(f"(A) coset, relaxed criterion:      {hitA}/{ntrA} norm forms, first at trial {firstA}"
          f"   deg C = {npad//d}   [{time.time()-t0:.0f}s]", flush=True)

    # (B),(Z) sparse correction g = a0 + sum a_{i+1} X^(2^i), deg g < deg Q
    exps = [0] + [1 << i for i in range(0, degQ.bit_length()) if (1 << i) < degQ]
    k = degQ // d
    t0 = time.time()
    hitB = hitZ = 0
    firstB = None
    for t in range(1, ntr + 1):
        g = [0] * degQ
        for e in exps:
            g[e] = random.randrange(p)
        _, facs = (Qp - nmod_poly(g, p)).factor()
        # strict: at least k distinct irreducible factors of degree d
        if sum(1 for h, mu in facs if h.degree() == d) >= k:
            hitZ += 1
        # relaxed: a sub-product H of degree k*d whose factors all have degree divisible by d
        reach = {0}
        for h, mu in facs:
            if h.degree() % d == 0:
                w = h.degree() // d
                for _ in range(mu):
                    reach |= {s + w for s in reach if s + w <= k}
        if k in reach:
            hitB += 1
            firstB = firstB or t
    print(f"(B) correction, relaxed criterion: {hitB}/{ntr} decompositions, first at trial {firstB}"
          f"   k = {k}, deg a = {degQ - k*d}, |supp g| = {len(exps)}   [{time.time()-t0:.0f}s]")
    print(f"(Z) correction, strict Def. 1:     {hitZ}/{ntr}")


if __name__ == "__main__":
    main()
