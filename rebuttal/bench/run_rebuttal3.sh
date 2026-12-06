#!/usr/bin/env bash
# EUROCRYPT'27 #699 rebuttal, third queue (bench_m16): the decomposition of [24] on the UNFOLDED
# polynomial (r = 1, no scalar filter) against the coset, on the ring of set IV. This is the
# literal "use [24] instead" baseline. Sequential; same conventions as run_rebuttal2.sh.
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BD=${BENCH:-$HERE/build_sys/bench_m16}
LOGDIR=${LOGDIR:-$HERE/../logs}; mkdir -p "$LOGDIR"
TH=${THREADS:-8}
OUT=$LOGDIR/${TAG:-rebuttal_m16_v4}.log
[ -x "$BD" ] || { echo "bench_m16 not built at $BD" >&2; exit 1; }

run(){ # label m p A B sup ordr bits kaps extra...
  local label=$1 m=$2 p=$3 A=$4 B=$5 sup=$6 r=$7 bits=$8 kaps=$9; shift 9
  echo "" >>"$OUT"
  echo "########## $label :: m=$m p=$p A=$A B=$B sup=$sup ordr=$r bits=$bits $* :: $(date '+%F %T')" >>"$OUT"
  timeout "${TIMEOUT:-14400}" "$BD" m=$m p=$p A=$A B=$B bits=$bits ordr=$r sup=$sup \
      kaps="$kaps" threads=$TH "$@" >>"$OUT" 2>&1
  echo "exit=$? ($label)" >>"$OUT"; }

run G3-r1-corr 45193 8191 8101 17 hex 1 1500 "6,9,12" shift=100
echo "ALL DONE $(date '+%F %T')" >>"$OUT"
