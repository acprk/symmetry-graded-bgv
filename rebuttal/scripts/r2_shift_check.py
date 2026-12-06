#!/usr/bin/env python3
"""Check: at r=2, does the constant shift Q -> Q-u remove the fixed divisor of the
direct coset Q+(Gamma)?   P_A(x) = x*Q(x^2) = u*x + x*(Q(x^2)-u).
Counts norm forms (Lemma normcrit: d | deg(h)*mult(h) for every irreducible h)
in the pencil Gamma + c*(Q-u), c in F_p^*, for every u in F_p.
Usage: r2_shift_check.py p A B d
"""
import sys
from sympy import Poly, symbols

Y = symbols("Y")


def padd(a, b, p):
    n = max(len(a), len(b))
    a = a + [0] * (n - len(a))
    b = b + [0] * (n - len(b))
    return [(x + y) % p for x, y in zip(a, b)]


def pmul(a, b, p):
    r = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        if x:
            for j, y in enumerate(b):
                r[i + j] = (r[i + j] + x * y) % p
    return r


def interp(pts, p):
    """Lagrange interpolation, coefficients low->high."""
    xs = [x for x, _ in pts]
    full = [1]
    for x in xs:
        full = pmul(full, [(-x) % p, 1], p)
    res = [0] * len(xs)
    for xi, yi in pts:
        # full / (X - xi) by synthetic division
        q = [0] * (len(full) - 1)
        carry = 0
        for k in range(len(full) - 1, 0, -1):
            carry = (full[k] + carry * xi) % p
            q[k - 1] = carry
        den = 0
        for k in range(len(q) - 1, -1, -1):
            den = (den * xi + q[k]) % p
        s = yi * pow(den, -1, p) % p
        res = [(r + s * c) % p for r, c in zip(res, q)]
    return res


def is_norm_form(coeffs, p, d):
    P = Poly(list(reversed(coeffs)), Y, modulus=p)
    _, facs = P.factor_list()
    return all((h.degree() * mu) % d == 0 for h, mu in facs)


def main():
    p, A, B, d = map(int, sys.argv[1:5])
    pts = {}
    for eta in range(-B, B + 1):
        for lam in range(-B, B + 1):
            x = (eta * A + lam) % p
            assert x not in pts, "radix not B-injective"
            pts[x] = lam % p
    P = interp(sorted(pts.items()), p)
    while P and P[-1] == 0:
        P.pop()
    assert all(c == 0 for c in P[0::2]), "P_A not odd"
    if len(sys.argv) > 5 and sys.argv[5] == "1":
        # r=1 control: no fold, target P_A itself on the full support
        Q = P[:]
        supp = sorted(pts)
    else:
        Q = P[1::2]
        supp = sorted({x * x % p for x in pts if x})
    n = len(supp)
    npad = d * ((n + d - 1) // d)
    print(f"p={p} A={A} B={B} d={d}: deg P_A={len(P)-1}, deg Q={len(Q)-1}, n={n}, n'={npad}")

    def Qval(z, u):
        v = 0
        for c in reversed(Q):
            v = (v * z + c) % p
        return (v - u) % p

    good_u = 0
    rows = []
    for u in range(p):
        Qu = Q[:]
        Qu[0] = (Qu[0] - u) % p
        roots_on_supp = sum(1 for y in supp if Qval(y, u) == 0)
        # pad Gamma with smallest points off the support that are not roots of Q-u
        G = [1]
        for y in supp:
            G = pmul(G, [(-y) % p, 1], p)
        z, added = 0, 0
        while added < npad - n:
            if z not in supp and Qval(z, u) != 0:
                G = pmul(G, [(-z) % p, 1], p)
                added += 1
            z += 1
        cnt = 0
        for c in range(1, p):
            F = padd(G, [c * q % p for q in Qu], p)
            if is_norm_form(F, p, d):
                cnt += 1
        rows.append((u, roots_on_supp, cnt))
        if cnt:
            good_u += 1
    print("u=0 (direct coset): fixed roots on support =", rows[0][1], " norm forms =", rows[0][2])
    free = [r for r in rows if r[1] == 0]
    print(f"shifts u with no root of Q-u on the support: {len(free)} of {p}")
    if free:
        cs = [r[2] for r in free]
        print(f"  norm forms per such u: min={min(cs)} mean={sum(cs)/len(cs):.2f} max={max(cs)} (of {p-1})")
        print(f"  such u with at least one norm form: {sum(1 for c in cs if c)}")
    bad = [r for r in rows if r[1] > 0]
    print(f"shifts u with a root on the support: {len(bad)}; of these with a norm form: {sum(1 for r in bad if r[2])}")
    print("first rows (u, roots on support, norm forms):", rows[:8])


if __name__ == "__main__":
    main()
