#!/usr/bin/env bash
# EUROCRYPT'27 #699 rebuttal, fifth queue: re-run of everything quoted in the rebuttal.
#   Part A  bench_m16, third pass (seed=3) of the seven comparison sets at the quoted kappa,
#           and of the r = 2 / r = 6 rows of the order table.
#   Part B  end-to-end thin bootstrapping (the paper's driver, same flags as newexp/run_batch.sh)
#           on the four rings of the capacity table: sets IV, V (h=12) and 8101, 14401 (h=26),
#           arms BASELINE / scalar filter / composed.  Logs go to rebuttal_ec27/logs/e2e, NOT to
#           the artifact's newexp/logs, so the paper's result files are untouched.
#   Part C  bench_m16 at r = 1 with the correction arms enabled: the decomposition of Zhao et al.
#           on the UNFOLDED polynomial.  Last, because its offline search may be long.
# Sequential; one context at a time.
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BD=${BENCH:-$HERE/build_sys/bench_m16}
LOGDIR=${LOGDIR:-$HERE/../logs}; mkdir -p "$LOGDIR" "$LOGDIR/e2e"
TH=${THREADS:-8}
OUT=$LOGDIR/${TAG:-rebuttal_m16_v6}.log
ARTIFACT=${ARTIFACT:-$HERE/../../release/symmetry-graded-bgv}
FATBOOT=${FATBOOT:-$HERE/../../upload/ours/fatboot-driver/build/fatboot}
[ -x "$BD" ] || { echo "bench_m16 not built at $BD" >&2; exit 1; }
[ -x "$FATBOOT" ] || { echo "driver not found: $FATBOOT" >&2; exit 1; }

run(){ # label m p A B sup ordr bits kaps extra...
  local label=$1 m=$2 p=$3 A=$4 B=$5 sup=$6 r=$7 bits=$8 kaps=$9; shift 9
  echo "" >>"$OUT"
  echo "########## $label :: m=$m p=$p A=$A B=$B sup=$sup ordr=$r bits=$bits $* :: $(date '+%F %T')" >>"$OUT"
  timeout "${TIMEOUT:-14400}" "$BD" m=$m p=$p A=$A B=$B bits=$bits ordr=$r sup=$sup \
      kaps="$kaps" threads=$TH "$@" >>"$OUT" 2>&1
  echo "exit=$? ($label)" >>"$OUT"; }

e2e(){ # tsv hw pass idx...   arms: everything listed for the ring except NORMONLY
  local tsv=$1 HW=$2 PASS=$3; shift 3
  local SEL="$*"
  cd "$ARTIFACT" || return 1
  while IFS=$'\t' read -r idx p pm m q1 q2 d ns bits aux4 aux6 arms; do
    [[ "$idx" =~ ^# ]] && continue
    grep -qw "$idx" <<< "$SEL" || continue
    local EOUT=$LOGDIR/e2e/set${idx}_p${p}_h${HW}_pass${PASS}.log
    export HELIB_ZZX_CACHE_DIR=$ARTIFACT/newexp/cache/i${idx}; mkdir -p "$HELIB_ZZX_CACHE_DIR"
    IFS=',' read -ra ARMS <<< "$arms"
    for MODE in "${ARMS[@]}"; do
      [ "$MODE" = NORMONLY ] && continue
      [ "$MODE" = ORDER6 ] && [ "$aux4" != "-" ] && continue
      [ "$MODE" = ORDER6_COMPOSED ] && [ "$aux4" != "-" ] && continue
      . newexp/arms.sh
      echo "########## SET $idx p=$p m=$m d=$d :: $MODE :: aux=$AUX :: pass$PASS :: h=$HW :: $(date '+%F %T') ##########" >> "$EOUT"
      /usr/bin/time -f "WALL=%e s MAXRSS=%M kB" timeout "${TIMEOUT:-5400}" \
        "$FATBOOT" i=$idx h=$HW t=-1 newbts=1 newks=1 thick=0 repeat=1 >> "$EOUT" 2>&1
      echo "exit=$? ($MODE pass$PASS)" >> "$EOUT"
    done
    echo "SET_DONE $idx" >> "$EOUT"
  done < "$tsv"
  cd "$HERE" || return 1
}

# ---- Part A ----
run G1-setV-pass3  50731 65537  256 17 box   4 1500 "6" seed=3
run G1-setIV-pass3 45193  8191 8101 17 boxcl 6 1500 "6" seed=3
run G1-80B-pass3   50731  2521   71 17 box   4 1500 "6" seed=3
run G1-80C-pass3   45193 13457  116 17 box   4 1500 "6" seed=3
run G1-128A-pass3  57521  8101   90 24 box   4 1500 "9" seed=3
run G1-128B-pass3  54359 14401  120 24 box   4 1500 "9" seed=3
run G1-128C-pass3  53983  2917   54 24 box   4 1500 "9" seed=3
run G2-r2-shift-pass2 45193 8191 8101 17 hex 2 1500 "6" corr=0 shift=2
run G2-r6-pass2       45193 8191 8101 17 hex 6 1500 "4" corr=0
echo "PART A DONE $(date '+%F %T')" >>"$OUT"

# ---- Part B ----
e2e "$ARTIFACT/newexp/cases.tsv"   12 9 3 4
e2e "$ARTIFACT/newexp/sets128.tsv" 26 9 32 33
echo "PART B DONE $(date '+%F %T')" >>"$OUT"

# ---- Part C ----
TIMEOUT=10800 run G3-r1-corr 45193 8191 8101 17 hex 1 1500 "6" shift=100
echo "ALL DONE $(date '+%F %T')" >>"$OUT"
