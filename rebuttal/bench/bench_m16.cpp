// ===========================================================================
// bench_m16 -- stage-level digit-extraction harness, generation 5 (rebuttal).
//
// Same context, key, support and input as bench_m15; the evaluators below all compute
// the SAME folded polynomial Q on ciphertexts, back to back:
//
//   RESULT  scalar axis only: BSGS on Q at kappa ~ sqrt(deg Q)
//   ORBIT   coset:            c*(Gamma + Q/c) with Gamma + Q/c = Orb_d(C)       (the paper)
//   CORRN0  degree rounding + CONSTANT correction:  Q + Gamma - g0 = Orb_d(C)
//   CORRN   degree rounding + sparse correction g = g0 + sum_j g_j Y^(2^j)      (Def. 2 of
//           Zhao et al., all exponents 2^j < deg Q)
//   CORRA0  remainder + constant correction:        Q - g0 = lc * a * H, H = Orb_d(C_H)
//   CORRA   remainder + sparse correction g         (the shape of their Eq. (3.2.1))
// The correction arms use the RELAXED norm criterion, share one set of baby steps between
// the base product, the remainder a and g, and exploit monic leading coefficients.
//
// `shift=u` (orders 1 and 2 only) is the free constant of the direct coset:
//   r=2:  P(x) = u*x + x*(Q(x^2)-u)        r=1:  P(x) = u + (P(x)-u)
// With shift=0 these are the direct cosets of the paper (fixed divisor, no norm form).
//
// Every arm is verified by decryption against the true low digit.
// ===========================================================================
#include <helib/helib.h>
#include <helib/ArgMap.h>
#include <NTL/BasicThreadPool.h>
#include <NTL/ZZ_pX.h>
#include <NTL/ZZ_pE.h>
#include <NTL/ZZ_pEX.h>
#include <NTL/ZZ_pXFactoring.h>
#include <NTL/ZZ_pEXFactoring.h>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <map>
#include <set>
#include <sstream>
#include <string>
#include <vector>
using namespace helib;
using namespace std;

static double now_s() {
  using namespace std::chrono;
  return duration<double>(steady_clock::now().time_since_epoch()).count();
}
static long MULTS = 0, AUTOS = 0;
static void mulCt(Ctxt& a, const Ctxt& b) { a.multiplyBy(b); MULTS++; }
static void sqCt(Ctxt& a) { a.square(); a.reLinearize(); MULTS++; }

static Ctxt orbitProduct(const Ctxt& A0, long d)
{
  if (d <= 1) return A0;
  long tb = 0; while ((1L << (tb + 1)) <= d) tb++;
  Ctxt B = A0; long cur = 1;
  for (long b = tb - 1; b >= 0; b--) {
    Ctxt t = B; t.frobeniusAutomorph(cur); AUTOS++; mulCt(B, t); cur *= 2;
    if ((d >> b) & 1L) { Ctxt u = A0; u.frobeniusAutomorph(cur); AUTOS++; mulCt(B, u); cur += 1; }
  }
  return B;
}

static vector<Ctxt> babySteps(const Ctxt& x, long kappa) {
  vector<Ctxt> b;
  b.push_back(Ctxt(x.getPubKey(), x.getPtxtSpace()));
  b.push_back(x);
  for (long i = 2; i <= kappa; i++) {
    long h = i / 2; Ctxt t = b[h];
    if (i - h == h) sqCt(t); else mulCt(t, b[i - h]);
    b.push_back(t);
  }
  return b;
}

// Horner over blocks of size kappa with PRECOMPUTED baby steps. Costs
// ceil((k+1)/kappa)-1 non-scalar multiplications, one fewer when the polynomial is monic
// and kappa | k (the top block is then the constant 1 and is absorbed into baby[kappa]).
static Ctxt bsgsBaby(const vector<Ctxt>& baby, const vector<NTL::ZZX>& co, long kappa,
                     bool monic = false) {
  const Ctxt& x = baby[1];
  long k = (long)co.size() - 1;
  long nb = (k + 1 + kappa - 1) / kappa;
  auto block = [&](long blk) {
    Ctxt part(x.getPubKey(), x.getPtxtSpace()); part.clear(); bool e = true;
    for (long i = 0; i < kappa; i++) {
      long idx = blk * kappa + i; if (idx > k) break;
      Ctxt t(x.getPubKey(), x.getPtxtSpace());
      if (i == 0) { t.clear(); t.addConstant(co[idx]); }
      else { t = baby[i]; t.multByConstant(co[idx]); }
      if (e) { part = t; e = false; } else part += t;
    }
    return part;
  };
  if (monic && k >= kappa && k % kappa == 0) {
    Ctxt acc = baby[kappa]; acc += block(nb - 2);
    for (long blk = nb - 3; blk >= 0; blk--) { mulCt(acc, baby[kappa]); acc += block(blk); }
    return acc;
  }
  Ctxt acc = block(nb - 1);
  for (long blk = nb - 2; blk >= 0; blk--) { mulCt(acc, baby[kappa]); acc += block(blk); }
  return acc;
}

static long clipKappa(long kappa, long k) {
  if (kappa > k + 1) kappa = k + 1;
  if (kappa < 1) kappa = 1;
  return kappa;
}

// sum_j gj[j] * y^(2^j): reuse baby[2^j] where available, square beyond.
static Ctxt evalSparse(const vector<Ctxt>& baby, long kappa, const vector<long>& gj) {
  const Ctxt& y = baby[1];
  Ctxt acc(y.getPubKey(), y.getPtxtSpace()); acc.clear();
  Ctxt pw = y; long e = 1;
  for (size_t j = 0; j < gj.size(); j++) {
    if (j > 0) { e *= 2; if (e <= kappa) pw = baby[e]; else sqCt(pw); }
    if (gj[j]) { Ctxt t = pw; t.multByConstant(NTL::to_ZZ(gj[j])); acc += t; }
  }
  return acc;
}

// Norm criterion. Returns true and a monic C over the slot field with Orb_d(C) = F when
// F (monic over F_p, d | deg F) is irreducible, or (relaxed) squarefree with every
// irreducible factor of degree divisible by d.
static bool normFactor(const NTL::ZZ_pX& F, long d, long relaxed, long skipirr,
                       NTL::ZZ_pEX& C, long& nfac)
{
  NTL::vec_pair_ZZ_pX_long facp;
  if (NTL::DetIrredTest(F)) {
    if (skipirr) return false;
    NTL::ZZ_pEX Fe = NTL::conv<NTL::ZZ_pEX>(F);
    NTL::vec_pair_ZZ_pEX_long fac; NTL::CanZass(fac, Fe);
    if (fac.length() != d) return false;
    C = fac[0].a; nfac = 1; return true;
  }
  if (!relaxed) return false;
  NTL::ZZ_pX gg = NTL::GCD(F, NTL::diff(F));
  if (NTL::deg(gg) != 0) return false;
  NTL::CanZass(facp, F);
  for (long i = 0; i < facp.length(); i++)
    if (facp[i].b != 1 || NTL::deg(facp[i].a) % d != 0) return false;
  NTL::set(C);
  for (long i = 0; i < facp.length(); i++) {
    NTL::ZZ_pEX hje = NTL::conv<NTL::ZZ_pEX>(facp[i].a);
    NTL::vec_pair_ZZ_pEX_long fj; NTL::CanZass(fj, hje);
    if (fj.length() != d) return false;
    C *= fj[0].a;
  }
  nfac = facp.length(); return true;
}

struct CorrPlan {
  bool have = false;
  long sgn = 1, g0 = 0, lc = 1, trial = 0, degA = -1;
  vector<long> gj;                 // coefficients of Y^(2^j)
  vector<NTL::ZZX> ck, coA;        // slot-encoded C and (monic) remainder a
};

int main(int argc, char** argv) {
  string kaps = "4,6,8";
  string sup = "hex";
  long m = 60697, p = 4003, A = 823, B = 20, bits = 900, ordr = 6, kappa = 0, reps = 1, nt = 1;
  long orbit = 1, relaxed = 1, skipirr = 0;
  long shift = 0;      // free constant for orders 1 and 2 (see header)
  long corr = 1;       // also run the correction-polynomial arms
  long gtrials = 200000, seed = 1;
  long cols = 3;       // key-switching columns (HElib's c)
  long kapR = 0;       // kappa of the scalar-only arm; 0 = ceil(sqrt(deg Q + 1))
  ArgMap().arg("cols", cols).arg("m", m).arg("p", p).arg("A", A).arg("B", B).arg("bits", bits)
      .arg("ordr", ordr).arg("kappa", kappa).arg("kaps", kaps).arg("reps", reps)
      .arg("sup", sup).arg("threads", nt).arg("orbit", orbit).arg("relaxed", relaxed)
      .arg("skipirr", skipirr).arg("shift", shift).arg("corr", corr)
      .arg("gtrials", gtrials).arg("seed", seed).arg("kapR", kapR).parse(argc, argv);
  NTL::SetNumThreads(nt);
  bool boxcl = (sup == "boxcl");
  bool hex = (sup == "hex") || boxcl;
  if (ordr < 1 || ordr > 32) { fprintf(stderr, "ordr must be in 1..32\n"); return 1; }
  if (shift && ordr > 2) { fprintf(stderr, "shift is only free for ordr in {1,2}\n"); return 1; }

  if (hex) {
    if (NTL::PowerMod(A % p, 6, p) != 1 || NTL::PowerMod(A % p, 3, p) == 1 ||
        NTL::PowerMod(A % p, 2, p) == 1 || (((A % p) * (A % p) - (A % p) + 1) % p) != 0) {
      fprintf(stderr, "A=%ld is not a primitive 6th root of unity mod p=%ld\n", A, p); return 1; }
  } else {
    if (NTL::PowerMod(A % p, 4, p) != 1 || NTL::PowerMod(A % p, 2, p) == 1 ||
        ((NTL::MulMod(A % p, A % p, p) + 1) % p) != 0) {
      fprintf(stderr, "A=%ld is not a primitive 4th root of unity mod p=%ld\n", A, p); return 1; }
  }

  double t0 = now_s();
  Context context = ContextBuilder<BGV>().m(m).p(p).r(1).bits(bits).c(cols).build();
  SecKey sk(context); sk.GenSecKey(); addFrbMatrices(sk);
  const PubKey& pk = sk;
  const EncryptedArray& ea = context.getEA();
  long d = context.getOrdP(), nslots = ea.size();
  printf("context m=%ld p=%ld d=%ld nslots=%ld  filter r=%ld  A=%ld  B=%ld  shift=%ld  setup=%.1fs\n",
         m, p, d, nslots, ordr, A, B, shift, now_s() - t0);
  fflush(stdout);

  NTL::ZZ pZZ = NTL::conv<NTL::ZZ>(p);
  NTL::ZZ_pPush push(pZZ);
  NTL::ZZ_pX Gslot; NTL::conv(Gslot, ea.getAlMod().getFactorsOverZZ()[0]);
  NTL::ZZ_pEPush pushE(Gslot);
  NTL::SetSeed(NTL::to_ZZ(seed));
  shift = ((shift % p) + p) % p;

  // ---- support ----
  vector<pair<long,long>> hexc;
  if (boxcl) {
    set<pair<long,long> > reg;
    for (long h = -B; h <= B; h++)
      for (long l = -B; l <= B; l++) reg.insert(make_pair(h, l));
    for (int it = 0; it < 6; it++) {
      set<pair<long,long> > add;
      for (set<pair<long,long> >::iterator i = reg.begin(); i != reg.end(); ++i)
        add.insert(make_pair(i->first + i->second, -i->first));
      reg.insert(add.begin(), add.end());
    }
    hexc.assign(reg.begin(), reg.end());
  } else {
    for (long h = -B; h <= B; h++)
      for (long l = -B; l <= B; l++)
        if (!hex || labs(h + l) <= B) hexc.push_back(make_pair(h, l));
  }
  set<pair<long,long> > hexset(hexc.begin(), hexc.end());
  for (size_t i = 0; i < hexc.size(); i++) {
    pair<long,long> img = hex
        ? make_pair(hexc[i].first + hexc[i].second, -hexc[i].first)
        : make_pair(hexc[i].second, -hexc[i].first);
    if (!hexset.count(img)) { printf("FATAL: support not A-stable\n"); return 1; }
  }
  map<long,long> lamOf;
  vector<pair<long,long> > testIn;
  for (size_t i = 0; i < hexc.size(); i++) {
    long h = hexc[i].first, l = hexc[i].second;
    long x = (((( h % p) * (A % p)) % p + l) % p + p) % p;
    long lv = ((l % p) + p) % p;
    map<long,long>::iterator it = lamOf.find(x);
    if (it != lamOf.end() && it->second != lv) { printf("FATAL: support not injective\n"); return 1; }
    lamOf[x] = lv; testIn.push_back(make_pair(x, lv));
  }
  long Ssize = (long)lamOf.size();
  if (Ssize != (long)hexc.size()) { printf("FATAL: support collision\n"); return 1; }
  printf("%s B=%ld |S_A|=%ld A-stable injective\n",
         boxcl ? "box-closure" : (hex ? "hexagon" : "box"), B, Ssize);

  // ---- the polynomial actually evaluated ----
  // r >= 2:  P(x) = c1*x + x^(r-1) * Q(x^r);   r = 1:  P(x) = shift + Q(x)
  long c1 = 0, u = 0, n = 0;
  NTL::ZZ_pX Poly;
  map<long,long> qval;
  // A nonzero shift must leave Q without a root on the folded support; advance it to the
  // first value that does (the admissible shifts are all but O(|S|) residues).
  if (shift && ordr <= 2) {
    for (;; shift = (shift + 1) % p) {
      bool hit = false;
      for (map<long,long>::iterator it = lamOf.begin(); it != lamOf.end() && !hit; ++it) {
        long x = it->first, lv = it->second;
        if (ordr == 1) hit = (lv == shift);
        else if (x != 0) hit = (lv == NTL::MulMod(shift, x, p));
      }
      if (!hit) break;
    }
    printf("shift used: %ld\n", shift);
  }
  if (ordr == 1) {
    for (map<long,long>::iterator it = lamOf.begin(); it != lamOf.end(); ++it)
      qval[it->first] = NTL::SubMod(it->second, shift, p);
    printf("generic (r=1): constant shift=%ld\n", shift);
  } else {
    u = ordr - 1;
    long A2 = NTL::MulMod(A % p, A % p, p);
    long den = ((1 - A2) % p + p) % p;
    c1 = (ordr >= 3 && den != 0) ? NTL::InvMod(den, p) : 0;
    if (ordr == 2) c1 = shift;
    for (map<long,long>::iterator it = lamOf.begin(); it != lamOf.end(); ++it) {
      long x = it->first, lv = it->second;
      if (x == 0) continue;
      long y = NTL::PowerMod(x, ordr, p);
      long t = NTL::SubMod(lv, NTL::MulMod(x, c1, p), p);
      long v = NTL::MulMod(t, NTL::InvMod(NTL::PowerMod(x, u, p), p), p);
      map<long,long>::iterator jt = qval.find(y);
      if (jt == qval.end()) qval[y] = v;
      else if (jt->second != v) { printf("FATAL: order-%ld structure violated at x=%ld\n", ordr, x); return 1; }
    }
  }
  n = (long)qval.size();
  {
    NTL::vec_ZZ_p xq, yq; xq.SetLength(n); yq.SetLength(n);
    long i = 0, zeros = 0;
    for (map<long,long>::iterator it = qval.begin(); it != qval.end(); ++it) {
      xq[i] = NTL::conv<NTL::ZZ_p>(it->first);
      yq[i] = NTL::conv<NTL::ZZ_p>(it->second); if (it->second == 0) zeros++; i++; }
    Poly = NTL::interpolate(xq, yq);
    printf("order-%ld filter: c1=%ld n=%ld degQ=%ld  roots of Q on the folded support=%ld\n",
           ordr, c1, n, (long)NTL::deg(Poly), zeros);
  }
  long D = NTL::deg(Poly);
  fflush(stdout);

  auto encP = [&](const NTL::ZZ_p& a) {
    NTL::ZZX cz; NTL::conv(cz, NTL::conv<NTL::ZZ_pX>(a));
    vector<NTL::ZZX> sv(nslots, cz); NTL::ZZX e; ea.encode(e, sv); return e; };
  auto encE = [&](const NTL::ZZ_pE& a) {
    NTL::ZZX cz; NTL::conv(cz, NTL::rep(a));
    vector<NTL::ZZX> sv(nslots, cz); NTL::ZZX e; ea.encode(e, sv); return e; };
  auto encPolyE = [&](const NTL::ZZ_pEX& C) {
    vector<NTL::ZZX> v; for (long i = 0; i <= NTL::deg(C); i++) v.push_back(encE(NTL::coeff(C, i))); return v; };
  // plaintext check of Orb_d(C)(y0) against a target value; returns +1, -1 or 0
  NTL::ZZ normExp = (NTL::power(pZZ, d) - 1) / (pZZ - 1);
  auto normSign = [&](const NTL::ZZ_pEX& C, long y0, const NTL::ZZ_p& target) {
    NTL::ZZ_pE v = NTL::eval(C, NTL::conv<NTL::ZZ_pE>(NTL::conv<NTL::ZZ_pX>(NTL::conv<NTL::ZZ_p>(y0))));
    NTL::ZZ_pE nv = NTL::power(v, normExp);
    NTL::ZZ_p nn = NTL::coeff(NTL::rep(nv), 0);
    if (NTL::deg(NTL::rep(nv)) > 0) return 0L;
    if (nn == target) return 1L;
    if (nn == -target) return -1L;
    return 0L; };

  vector<NTL::ZZX> co;
  for (long i = 0; i <= D; i++) co.push_back(encP(NTL::coeff(Poly, i)));

  // padded vanishing polynomial of the folded support
  long ntar = ((n + d - 1) / d) * d;
  if (ntar <= D) ntar += d;
  NTL::ZZ_pX G;
  { NTL::vec_ZZ_p roots; roots.SetLength(ntar);
    set<long> used; long i = 0;
    for (map<long,long>::iterator it = qval.begin(); it != qval.end(); ++it) {
      roots[i++] = NTL::conv<NTL::ZZ_p>(it->first); used.insert(it->first); }
    long z = 0;
    while (i < ntar) {
      while (used.count(z) || NTL::IsZero(NTL::eval(Poly, NTL::conv<NTL::ZZ_p>(z)))) z++;
      roots[i++] = NTL::conv<NTL::ZZ_p>(z); used.insert(z); z++; }
    NTL::BuildFromRoots(G, roots); }
  long y0 = qval.begin()->first;
  NTL::ZZ_p Qy0 = NTL::eval(Poly, NTL::conv<NTL::ZZ_p>(y0));

  // ================= ORBIT: coset search =================
  bool haveNorm = false; long cfound = -1, sgnF = 1; vector<NTL::ZZX> ck;
  if (orbit && d >= 2 && n >= 2) {
    printf("coset: n=%ld padded to n'=%ld (d=%ld)\n", n, ntar, d);
    double ts = now_s(); long tried = 0;
    for (long c = 1; c < p; c++) {
      NTL::ZZ_pX F = Poly + NTL::conv<NTL::ZZ_p>(c) * G;
      if (NTL::deg(F) != ntar) continue;
      NTL::MakeMonic(F); tried++;
      NTL::ZZ_pEX C; long nfac = 0;
      if (!normFactor(F, d, relaxed, skipirr, C, nfac)) continue;
      sgnF = normSign(C, y0, Qy0 / NTL::conv<NTL::ZZ_p>(c));
      printf("coset: c=%ld after %ld trials, %.2fs, %s, %ld F_p-factor(s), deg C=%ld, plain-check sign=%ld\n",
             c, tried, now_s() - ts, nfac == 1 ? "IRREDUCIBLE" : "RELAXED", nfac, (long)NTL::deg(C), sgnF);
      if (!sgnF) { printf("coset: plain check FAILED\n"); break; }
      ck = encPolyE(C); cfound = c; haveNorm = true; break;
    }
    if (!haveNorm) printf("coset: no norm form among %ld members (%.2fs)\n", tried, now_s() - ts);
    fflush(stdout);
  }

  // correction g = g0 + sum_{j<ne} g_j Y^(2^j). ne = 0: constants, enumerated in order;
  // ne = nexpFull: the full family of Def. 2 (all 2^j < deg Q), sampled at random.
  long nexpFull = 0; while ((1L << nexpFull) < D) nexpFull++;
  auto drawG = [&](long ne, long t, long& g0, vector<long>& gj, NTL::ZZ_pX& g) {
    gj.assign(ne, 0); NTL::clear(g);
    g0 = (ne == 0) ? (t % p) : NTL::RandomBnd(p);
    NTL::SetCoeff(g, 0, NTL::conv<NTL::ZZ_p>(g0));
    for (long j = 0; j < ne; j++) { gj[j] = NTL::RandomBnd(p);
      NTL::SetCoeff(g, 1L << j, NTL::coeff(g, 1L << j) + NTL::conv<NTL::ZZ_p>(gj[j])); } };

  // ---- CORRN: Q + Gamma - g = Orb_d(C) ----
  auto searchN = [&](long ne, const char* tag, CorrPlan& P) {
    double ts = now_s(); long lim = (ne == 0) ? p - 1 : gtrials;
    for (long t = 1; t <= lim; t++) {
      NTL::ZZ_pX g; long g0; vector<long> gj; drawG(ne, t, g0, gj, g);
      NTL::ZZ_pX F = G + Poly - g;
      NTL::ZZ_pEX C; long nfac = 0;
      if (!normFactor(F, d, relaxed, skipirr, C, nfac)) continue;
      P.sgn = normSign(C, y0, Qy0 - NTL::eval(g, NTL::conv<NTL::ZZ_p>(y0)));
      printf("%s: found at trial %ld, %.2fs, %ld F_p-factor(s), deg C=%ld, |supp g|=%ld, plain-check sign=%ld\n",
             tag, t, now_s() - ts, nfac, (long)NTL::deg(C), ne + 1, P.sgn);
      if (!P.sgn) { printf("%s: plain check FAILED\n", tag); return; }
      P.ck = encPolyE(C); P.g0 = g0; P.gj = gj; P.trial = t; P.have = true; return;
    }
    printf("%s: none in %ld trials (%.2fs)\n", tag, lim, now_s() - ts); };

  // ---- CORRA: Q - g = lc * a * H, H = Orb_d(C_H), deg H = d*floor(D/d), a monic ----
  long kA = D / d;
  auto searchA = [&](long ne, const char* tag, CorrPlan& P) {
    double ts = now_s(); long lim = (ne == 0) ? p - 1 : gtrials;
    for (long t = 1; t <= lim; t++) {
      NTL::ZZ_pX g; long g0; vector<long> gj; drawG(ne, t, g0, gj, g);
      NTL::ZZ_pX Fm = Poly - g;
      if (NTL::deg(Fm) != D) continue;
      NTL::ZZ_p lc = NTL::LeadCoeff(Fm); NTL::MakeMonic(Fm);
      NTL::vec_pair_ZZ_pX_long fac; NTL::CanZass(fac, Fm);
      // 0/1 knapsack over the simple factors with d | degree, target weight kA
      vector<long> par(kA + 1, -2), from(kA + 1, -1); par[0] = -1;
      for (long i = 0; i < fac.length(); i++) {
        if (fac[i].b != 1 || NTL::deg(fac[i].a) % d != 0) continue;
        long w = NTL::deg(fac[i].a) / d;
        for (long s = kA; s >= w; s--)
          if (par[s] == -2 && par[s - w] != -2) { par[s] = s - w; from[s] = i; }
      }
      if (par[kA] == -2) continue;
      NTL::ZZ_pX H; NTL::set(H); NTL::ZZ_pEX C; NTL::set(C); long used = 0; bool okc = true;
      for (long s = kA; s > 0; s = par[s]) {
        const NTL::ZZ_pX& h = fac[from[s]].a; H *= h; used++;
        NTL::ZZ_pEX he = NTL::conv<NTL::ZZ_pEX>(h);
        NTL::vec_pair_ZZ_pEX_long fj; NTL::CanZass(fj, he);
        if (fj.length() != d) { okc = false; break; }
        C *= fj[0].a;
      }
      if (!okc || NTL::deg(H) != kA * d) continue;
      NTL::ZZ_pX a = Fm / H;                                  // monic
      P.sgn = normSign(C, y0, NTL::eval(H, NTL::conv<NTL::ZZ_p>(y0)));
      printf("%s: found at trial %ld, %.2fs, k=%ld, deg a=%ld, %ld norm factor(s), |supp g|=%ld, plain-check sign=%ld\n",
             tag, t, now_s() - ts, kA, (long)NTL::deg(a), used, ne + 1, P.sgn);
      if (!P.sgn) { printf("%s: plain check FAILED\n", tag); return; }
      P.ck = encPolyE(C);
      for (long i = 0; i <= NTL::deg(a); i++) P.coA.push_back(encP(NTL::coeff(a, i)));
      P.degA = NTL::deg(a); P.lc = NTL::conv<long>(NTL::rep(lc));
      P.g0 = g0; P.gj = gj; P.trial = t; P.have = true; return;
    }
    printf("%s: none in %ld trials (%.2fs)\n", tag, lim, now_s() - ts); };

  CorrPlan N0, NF, A0, AF;
  if (corr && orbit && d >= 2 && ordr >= 1) {
    searchN(0, "corrN0", N0); fflush(stdout);
    searchN(nexpFull, "corrN ", NF); fflush(stdout);
    if (kA >= 1) { searchA(0, "corrA0", A0); fflush(stdout);
                   searchA(nexpFull, "corrA ", AF); fflush(stdout); }
  }

  // ---- encrypted input ----
  vector<long> lam(nslots);
  Ptxt<BGV> ptx(context);
  for (long i = 0; i < nslots; i++) {
    pair<long,long>& pr = testIn[i % testIn.size()];
    ptx[i] = NTL::ZZX(pr.first); lam[i] = pr.second;
  }
  Ctxt base(pk); pk.Encrypt(base, ptx);

  vector<long> kapList;
  { stringstream ss(kaps); string tok;
    while (getline(ss, tok, ',')) if (!tok.empty()) kapList.push_back(atol(tok.c_str())); }
  if (kappa > 0) { kapList.clear(); kapList.push_back(kappa); }

  // powers x^r (fold) and x^(r-1) (assembly); r=1 needs neither
  auto powers = [&](Ctxt& xr, Ctxt& xu) {
    if (ordr == 1) { xr = base; return; }
    Ctxt x2 = base; sqCt(x2);
    if (ordr == 2)      { xr = x2; xu = base; }
    else if (ordr == 3) { Ctxt x3 = x2; mulCt(x3, base); xr = x3; xu = x2; }
    else if (ordr == 4) { Ctxt x3 = x2; mulCt(x3, base); Ctxt x4 = x2; sqCt(x4); xr = x4; xu = x3; }
    else if (ordr == 6) { Ctxt x3 = x2; mulCt(x3, base); Ctxt x6 = x3; sqCt(x6);
                          Ctxt x5 = x3; mulCt(x5, x2); xr = x6; xu = x5; }
    else                { xu = base; for (long e = 2; e <= ordr - 1; e++) mulCt(xu, base);
                          xr = xu; mulCt(xr, base); } };
  // P(x) from Q(x^r)
  auto assemble = [&](Ctxt& q, const Ctxt& xu) {
    if (ordr == 1) { q.addConstant(NTL::to_ZZ(shift)); return; }
    mulCt(q, xu);
    if (c1) { Ctxt lin = base; lin.multByConstant(NTL::to_ZZ(c1)); q += lin; } };
  auto verify = [&](const Ctxt& res) -> const char* {
    vector<NTL::ZZX> out;
    try { ea.decrypt(res, sk, out); }
    catch (const helib::LogicError&) { return "NOISE"; }
    long bad = 0;
    for (long i = 0; i < nslots; i++) {
      if (NTL::deg(out[i]) > 0) { bad++; continue; }
      long got = ((NTL::conv<long>(NTL::coeff(out[i], 0)) % p) + p) % p;
      if (got != lam[i]) bad++; }
    return bad == 0 ? "CORRECT" : "WRONG"; };
  auto report = [&](const char* arm, long kap, double el, long cap, const Ctxt& res) {
    printf("%-6s %6ld %9.3f %7ld %9ld %-8s %ld\n", arm, kap, el, MULTS, cap, verify(res), AUTOS);
    fflush(stdout); };
  // g(y): constants are free; otherwise the squaring chain beyond the shared baby steps
  auto addG = [&](Ctxt& acc, const vector<Ctxt>& baby, long ke, const CorrPlan& P) {
    if (!P.gj.empty()) acc += evalSparse(baby, ke, P.gj);
    acc.addConstant(NTL::to_ZZ(P.g0)); };

  printf("\nRESULT r=%ld degEval=%ld |S|=%ld d=%ld\n", ordr, D, Ssize, d);
  printf("%-6s %6s %9s %7s %9s %-8s %s\n", "ARM", "kappa", "time_s", "mults", "cap_used", "verify", "autos");

  for (long rep = 0; rep < reps; rep++) { // ---- scalar axis only, at its own kappa ----
    long kr = kapR; if (kr <= 0) { kr = 1; while (kr * kr < D + 1) kr++; }
    MULTS = AUTOS = 0; double s0 = now_s(); long c0 = base.bitCapacity();
    Ctxt xr(pk), xu(pk); powers(xr, xu);
    long ke = clipKappa(kr, D);
    vector<Ctxt> baby = babySteps(xr, ke);
    Ctxt res = bsgsBaby(baby, co, ke); assemble(res, xu);
    double el = now_s() - s0;
    report("RESULT", kr, el, c0 - res.bitCapacity(), res);
  }

  for (size_t ki = 0; ki < kapList.size(); ki++) {
    long kap = kapList[ki];
    for (long rep = 0; rep < reps; rep++) {
      if (haveNorm) { // ---- coset ----
        MULTS = AUTOS = 0; double s0 = now_s(); long c0 = base.bitCapacity();
        Ctxt xr(pk), xu(pk); powers(xr, xu);
        long ke = clipKappa(kap, (long)ck.size() - 1);
        vector<Ctxt> baby = babySteps(xr, ke);
        Ctxt orb = orbitProduct(bsgsBaby(baby, ck, ke, true), d);
        if (sgnF < 0) orb.negate();
        orb.multByConstant(NTL::to_ZZ(cfound));
        assemble(orb, xu);
        double el = now_s() - s0;
        report("ORBIT", kap, el, c0 - orb.bitCapacity(), orb);
      }
      for (int v = 0; v < 2; v++) { // ---- correction + degree rounding ----
        const CorrPlan& P = v ? NF : N0; if (!P.have) continue;
        MULTS = AUTOS = 0; double s0 = now_s(); long c0 = base.bitCapacity();
        Ctxt xr(pk), xu(pk); powers(xr, xu);
        long ke = clipKappa(kap, (long)P.ck.size() - 1);
        vector<Ctxt> baby = babySteps(xr, ke);
        Ctxt orb = orbitProduct(bsgsBaby(baby, P.ck, ke, true), d);
        if (P.sgn < 0) orb.negate();
        addG(orb, baby, ke, P);
        assemble(orb, xu);
        double el = now_s() - s0;
        report(v ? "CORRN" : "CORRN0", kap, el, c0 - orb.bitCapacity(), orb);
      }
      for (int v = 0; v < 2; v++) { // ---- correction + remainder a ----
        const CorrPlan& P = v ? AF : A0; if (!P.have) continue;
        MULTS = AUTOS = 0; double s0 = now_s(); long c0 = base.bitCapacity();
        Ctxt xr(pk), xu(pk); powers(xr, xu);
        long ke = clipKappa(kap, max((long)P.ck.size(), (long)P.coA.size()) - 1);
        vector<Ctxt> baby = babySteps(xr, ke);
        Ctxt orb = orbitProduct(bsgsBaby(baby, P.ck, ke, true), d);
        if (P.sgn < 0) orb.negate();
        if (P.degA >= 1) { Ctxt av = bsgsBaby(baby, P.coA, ke, true); mulCt(orb, av); }
        orb.multByConstant(NTL::to_ZZ(P.lc));
        addG(orb, baby, ke, P);
        assemble(orb, xu);
        double el = now_s() - s0;
        report(v ? "CORRA" : "CORRA0", kap, el, c0 - orb.bitCapacity(), orb);
      }
    }
  }
  printf("=== m16 done ===\n");
  return 0;
}
