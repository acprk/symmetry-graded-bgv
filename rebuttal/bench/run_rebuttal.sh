#!/usr/bin/env bash
# EUROCRYPT'27 #699 rebuttal: stage-level measurements on ciphertexts (bench_m16).
#
#   Group 1 (Reviewer B: coset vs. correction polynomial), one context per row:
#     RESULT | ORBIT | CORRN0 | CORRN | CORRA0 | CORRA      (see the header of bench_m16.cpp)
#   Group 2 (the condition r >= 3), one ring, r in {1,2,6}; r = 1, 2 with the free shift.
#
# Runs are sequential; each line of the queue is one context. The scalar-only arm runs at
# kappa = ceil(sqrt(deg Q + 1)); `kaps` is swept by the orbit arms only.
# The shift=0 controls (direct cosets, no norm form) are exhaustive plaintext scans, see
# scratch/r2_shift_census.py; they have no encrypted arm to run.
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BD=${BENCH:-$HERE/build_sys/bench_m16}
LOGDIR=${LOGDIR:-$HERE/../logs}; mkdir -p "$LOGDIR"
TH=${THREADS:-8}
OUT=$LOGDIR/${TAG:-rebuttal_m16_v2}.log
[ -x "$BD" ] || { echo "bench_m16 not built at $BD" >&2; exit 1; }

run(){ # label m p A B sup ordr bits kaps extra...
  local label=$1 m=$2 p=$3 A=$4 B=$5 sup=$6 r=$7 bits=$8 kaps=$9; shift 9
  echo "" >>"$OUT"
  echo "########## $label :: m=$m p=$p A=$A B=$B sup=$sup ordr=$r bits=$bits $* :: $(date '+%F %T')" >>"$OUT"
  timeout "${TIMEOUT:-14400}" "$BD" m=$m p=$p A=$A B=$B bits=$bits ordr=$r sup=$sup \
      kaps="$kaps" threads=$TH "$@" >>"$OUT" 2>&1
  echo "exit=$? ($label)" >>"$OUT"; }

case "${1:-all}" in
g1|all)
  run G1-setV    50731 65537  256 17 box   4 1500 "4,6,8"
  run G1-setIV   45193  8191 8101 17 boxcl 6 1500 "4,6,8"
  ;;&
g2|all)
  run G2-r2-shift 45193 8191 8101 17 hex 2 1500 "4,6,8"  corr=0 shift=2
  run G2-r6       45193 8191 8101 17 hex 6 1500 "3,4,6"  corr=0
  ;;&
g1b|all)
  run G1-80B     50731  2521   71 17 box   4 1500 "4,6,8"
  run G1-128A    57521  8101   90 24 box   4 1500 "6,9,12"
  ;;&
g2b|all)
  run G2-r1-shift 45193 8191 8101 17 hex 1 1500 "6,9,12" corr=0 shift=100
  ;;
esac
echo "ALL DONE ${1:-all} $(date '+%F %T')" >>"$OUT"
