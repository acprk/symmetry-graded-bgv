#!/usr/bin/python3
"""Exhaustive census of one coset pencil: for EVERY c in F_p^*, is F_c = Gamma + c*Q a norm form?

Answers, per parameter set, the finite question behind the asymptotic density: how many norm
forms does the pencil actually contain, against the prediction Pi_d(n') * (p-1).

Support and folded polynomial as in the paper:
  region box    : [-B,B]^2 under eta*A + lambda                (order four, A^2 = -1)
  region boxcl  : union of M_A^i [-B,B]^2, i < 3               (order six,  A^2 = A - 1),
                  values propagated by P(Ax) = A^{-1}(P(x) - x)
  P_A = c1*X + X^(r-1) * Q(X^r), c1 = 1/(1 - A^2);  Gamma = vanishing polynomial of the folded
  support, padded to n' = d*ceil(n/d) by the smallest residues off the support with Q != 0.
With extra=1 a second, independent pencil is also counted: the same Gamma padded by d more
roots (degree n' + d), to show that the search is not confined to one pencil.

Usage: full_pencil_census.py label p aux B box|boxcl r d extra outdir
"""
import sys
import time
from flint import nmod_poly

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from r2_shift_census import interp, pi_density  # noqa: E402


def build(p, A, B, region, r):
    pts = {}
    for eta in range(-B, B + 1):
        for lam in range(-B, B + 1):
            x = (eta * A + lam) % p
            assert x not in pts, "radix not injective on the box"
            pts[x] = lam % p
    if region == "boxcl":
        Ainv = pow(A, -1, p)
        layer = dict(pts)
        for _ in range(2):
            nxt = {}
            for x, v in layer.items():
                y, w = A * x % p, Ainv * (v - x) % p
                assert pts.get(y, w) == w, "closure is not consistent"
                nxt[y] = w
            pts.update(nxt)
            layer = nxt
    c1 = pow((1 - A * A) % p, -1, p)
    qv = {}
    for x, v in pts.items():
        if x == 0:
            continue
        y = pow(x, r, p)
        q = (v - c1 * x) * pow(pow(x, r - 1, p), -1, p) % p
        assert qv.get(y, q) == q, "order-r structure does not close"
        qv[y] = q
    return pts, qv


def census(p, d, supp, Qp, npad, out):
    n = len(supp)
    sset = set(supp)
    G = nmod_poly([1], p)
    for y in supp:
        G *= nmod_poly([(-y) % p, 1], p)
    z, added = 0, 0
    while added < npad - n:
        if z not in sset and int(Qp(z)) != 0:
            G *= nmod_poly([(-z) % p, 1], p)
            added += 1
        z += 1
    t0 = time.time()
    hits, sqf, irr, first = 0, 0, 0, None
    gaps, last = [], 0
    for c in range(1, p):
        _, facs = (G + Qp * c).factor()
        if all((h.degree() * mu) % d == 0 for h, mu in facs):
            hits += 1
            if all(mu == 1 for _, mu in facs):
                sqf += 1
            if len(facs) == 1 and facs[0][1] == 1:
                irr += 1
            if first is None:
                first = c
            gaps.append(c - last)
            last = c
    dens = pi_density(d, npad)
    pred = dens * (p - 1)
    line = (f"   n'={npad} deg C={npad // d} Pi_d(n')={dens:.5f}: norm forms {hits} of {p - 1} "
            f"(squarefree {sqf}, irreducible {irr}); predicted {pred:.1f}; first c={first}; "
            f"longest run without one={max(gaps) if gaps else p - 1}; {time.time() - t0:.0f}s")
    print(line, flush=True)
    out.write(line + "\n")
    out.flush()


def main():
    label, p, aux, B, region, r, d, extra, outdir = sys.argv[1:10]
    p, aux, B, r, d, extra = int(p), int(aux), int(B), int(r), int(d), int(extra)
    A = aux
    if r == 6 and (A * A - A + 1) % p != 0:
        A = p - aux
    if r == 6:
        assert (A * A - A + 1) % p == 0, "no order-six radix among +-aux"
    if r == 4:
        assert (A * A + 1) % p == 0, "aux is not an order-four radix"
    pts, qv = build(p, A, B, region, r)
    supp = sorted(qv)
    n = len(supp)
    Q = interp(supp, [qv[y] for y in supp], p)
    Qp = nmod_poly(Q, p)
    zeros = sum(1 for y in supp if int(Qp(y)) == 0)
    npad = d * ((n + d - 1) // d)
    with open(f"{outdir}/{label}.log", "w") as out:
        head = (f"{label}: p={p} A={A} B={B} region={region} r={r} d={d}: |S|={len(pts)}, n={n}, "
                f"deg Q={Qp.degree()}, zeros of Q on the folded support={zeros}")
        print(head, flush=True)
        out.write(head + "\n")
        census(p, d, supp, Qp, npad, out)
        if extra:
            out.write("   second pencil (d more pad roots):\n")
            census(p, d, supp, Qp, npad + d, out)


if __name__ == "__main__":
    main()
