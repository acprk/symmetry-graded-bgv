#!/usr/bin/env bash
# EUROCRYPT'27 #699 rebuttal, sixth queue: two more passes (seed=2, seed=3) of the r = 1 row with the
# correction arms enabled (the decomposition of Zhao et al. on the UNFOLDED polynomial), so that the
# row quoted in the response is a mean of three passes like the coset rows.  Sequential.
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BD=${BENCH:-$HERE/build_sys/bench_m16}
LOGDIR=${LOGDIR:-$HERE/../logs}; mkdir -p "$LOGDIR"
TH=${THREADS:-8}
OUT=$LOGDIR/${TAG:-rebuttal_m16_v7}.log
[ -x "$BD" ] || { echo "bench_m16 not built at $BD" >&2; exit 1; }

run(){ # label m p A B sup ordr bits kaps extra...
  local label=$1 m=$2 p=$3 A=$4 B=$5 sup=$6 r=$7 bits=$8 kaps=$9; shift 9
  echo "" >>"$OUT"
  echo "########## $label :: m=$m p=$p A=$A B=$B sup=$sup ordr=$r bits=$bits $* :: $(date '+%F %T')" >>"$OUT"
  timeout "${TIMEOUT:-14400}" "$BD" m=$m p=$p A=$A B=$B bits=$bits ordr=$r sup=$sup \
      kaps="$kaps" threads=$TH "$@" >>"$OUT" 2>&1
  echo "exit=$? ($label)" >>"$OUT"; }

TIMEOUT=10800 run G3-r1-corr-pass2 45193 8191 8101 17 hex 1 1500 "6" shift=100 seed=2
TIMEOUT=10800 run G3-r1-corr-pass3 45193 8191 8101 17 hex 1 1500 "6" shift=100 seed=3
echo "ALL DONE $(date '+%F %T')" >>"$OUT"
