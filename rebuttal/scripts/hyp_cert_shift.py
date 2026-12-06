#!/usr/bin/python3
"""Per-instance certificate of (H1)-(H4) of thm:monodromy for the shifted pencil at r = 2:
    F_c = Gamma_u + c*(Q - u),   P_A(x) = u*x + x*(Q(x^2) - u).
(H1) gcd(Q-u, Gamma) = 1   (H2) Q-u squarefree   (H3) p !| delta = n' - deg Q, deg Q >= 1
(H4) Delta(c) = disc_Y(F_c) is squarefree of degree 2n'-2-(delta-1).
Delta is recovered by evaluation at 2n' points and interpolation (needs p > 2n').

Usage: hyp_cert_shift.py p A B box|hex u d1,d2,...
"""
import sys
from flint import nmod_poly

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from r2_shift_census import interp  # noqa: E402


def main():
    p, A, B = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    region, u = sys.argv[4], int(sys.argv[5])
    ds = [int(t) for t in sys.argv[6].split(",")]
    pts = {}
    for eta in range(-B, B + 1):
        for lam in range(-B, B + 1):
            if region == "hex" and abs(eta + lam) > B:
                continue
            x = (eta * A + lam) % p
            assert x not in pts
            pts[x] = lam % p
    qv = {}
    for x, lam in pts.items():
        if x == 0:
            continue
        y = x * x % p
        v = lam * pow(x, -1, p) % p
        assert qv.get(y, v) == v
        qv[y] = v
    supp = sorted(qv)
    n = len(supp)
    Q = nmod_poly(interp(supp, [qv[y] for y in supp], p), p)
    Qu = Q - nmod_poly([u], p)
    sset = set(supp)
    print(f"p={p} A={A} B={B} region={region} u={u}: n={n}, deg(Q-u)={Qu.degree()}, "
          f"roots of Q-u on the folded support: {sum(1 for y in supp if int(Qu(y)) == 0)}")
    h2 = Qu.gcd(Qu.derivative()).degree() == 0
    for d in ds:
        npad = d * ((n + d - 1) // d)
        G = nmod_poly([1], p)
        for y in supp:
            G *= nmod_poly([(-y) % p, 1], p)
        z, added = 0, 0
        while added < npad - n:
            if z not in sset and int(Qu(z)) != 0:
                G *= nmod_poly([(-z) % p, 1], p)
                added += 1
            z += 1
        h1 = G.gcd(Qu).degree() == 0
        delta = npad - Qu.degree()
        h3 = delta % p != 0 and Qu.degree() >= 1
        want = 2 * npad - 2 - (delta - 1)
        N = 2 * npad
        assert p > N, "not enough evaluation points"
        cs = list(range(N))
        vals = [int((G + Qu * c).discriminant()) for c in cs]
        D = nmod_poly(interp(cs, vals, p), p)
        sqf = D.gcd(D.derivative()).degree() == 0
        h4 = D.degree() == want and sqf
        nroots = sum(m for _, m in D.roots())
        print(f" d={d:<3d} n'={npad} delta={delta}: H1={h1} H2={h2} H3={h3} "
              f"H4={h4} (deg Delta={D.degree()}, required {want}, squarefree={sqf}, F_p-roots={nroots})")


if __name__ == "__main__":
    main()
