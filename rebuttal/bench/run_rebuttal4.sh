#!/usr/bin/env bash
# EUROCRYPT'27 #699 rebuttal, fourth queue (bench_m16): second pass (seed=2) of the five sets of
# the comparison table that so far have a single run, at the kappa quoted in the rebuttal.
# Sequential; same conventions as run_rebuttal2.sh.
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BD=${BENCH:-$HERE/build_sys/bench_m16}
LOGDIR=${LOGDIR:-$HERE/../logs}; mkdir -p "$LOGDIR"
TH=${THREADS:-8}
OUT=$LOGDIR/${TAG:-rebuttal_m16_v5}.log
[ -x "$BD" ] || { echo "bench_m16 not built at $BD" >&2; exit 1; }

run(){ # label m p A B sup ordr bits kaps extra...
  local label=$1 m=$2 p=$3 A=$4 B=$5 sup=$6 r=$7 bits=$8 kaps=$9; shift 9
  echo "" >>"$OUT"
  echo "########## $label :: m=$m p=$p A=$A B=$B sup=$sup ordr=$r bits=$bits $* :: $(date '+%F %T')" >>"$OUT"
  timeout "${TIMEOUT:-14400}" "$BD" m=$m p=$p A=$A B=$B bits=$bits ordr=$r sup=$sup \
      kaps="$kaps" threads=$TH "$@" >>"$OUT" 2>&1
  echo "exit=$? ($label)" >>"$OUT"; }

run G1-80B-pass2  50731  2521  71 17 box 4 1500 "6" seed=2
run G1-80C-pass2  45193 13457 116 17 box 4 1500 "6" seed=2
run G1-128A-pass2 57521  8101  90 24 box 4 1500 "9" seed=2
run G1-128B-pass2 54359 14401 120 24 box 4 1500 "9" seed=2
run G1-128C-pass2 53983  2917  54 24 box 4 1500 "9" seed=2
echo "ALL DONE $(date '+%F %T')" >>"$OUT"
