#!/usr/bin/env bash
# EUROCRYPT'27 #699 rebuttal, second queue (bench_m16): the remaining order-four sets of the
# offline census, the free shift at r = 1, 2 on a second ring, and a second pass of sets V / IV
# with another seed for the random corrections (reproducibility of counts and timings).
# Sequential; one context per line. Same conventions as run_rebuttal.sh.
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BD=${BENCH:-$HERE/build_sys/bench_m16}
LOGDIR=${LOGDIR:-$HERE/../logs}; mkdir -p "$LOGDIR"
TH=${THREADS:-8}
OUT=$LOGDIR/${TAG:-rebuttal_m16_v3}.log
[ -x "$BD" ] || { echo "bench_m16 not built at $BD" >&2; exit 1; }

run(){ # label m p A B sup ordr bits kaps extra...
  local label=$1 m=$2 p=$3 A=$4 B=$5 sup=$6 r=$7 bits=$8 kaps=$9; shift 9
  echo "" >>"$OUT"
  echo "########## $label :: m=$m p=$p A=$A B=$B sup=$sup ordr=$r bits=$bits $* :: $(date '+%F %T')" >>"$OUT"
  timeout "${TIMEOUT:-14400}" "$BD" m=$m p=$p A=$A B=$B bits=$bits ordr=$r sup=$sup \
      kaps="$kaps" threads=$TH "$@" >>"$OUT" 2>&1
  echo "exit=$? ($label)" >>"$OUT"; }

# remaining order-four sets (coset vs. correction)
run G1-80C     45193 13457 116 17 box 4 1500 "6,8,10"
run G1-128B    54359 14401 120 24 box 4 1500 "6,9,12"
# free shift at r = 2 and r = 1 on a second ring (set V)
run G2V-r2-shift 50731 65537 256 17 box 2 1500 "4,6,8"  corr=0 shift=2
run G2V-r4       50731 65537 256 17 box 4 1500 "4,6,8"  corr=0
# second pass with another seed
run G1-setV-pass2  50731 65537  256 17 box   4 1500 "4,6,8" seed=2
run G1-setIV-pass2 45193  8191 8101 17 boxcl 6 1500 "4,6,8" seed=2
# long rows last
run G1-128C    53983  2917  54 24 box 4 1500 "9,12,16"
run G2V-r1-shift 50731 65537 256 17 box 1 1500 "6,9,12" corr=0 shift=100
echo "ALL DONE $(date '+%F %T')" >>"$OUT"
