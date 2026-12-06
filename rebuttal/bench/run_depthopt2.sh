#!/usr/bin/env bash
# Same-session BASELINE and ORDER4 (scalar filter only) runs for the three h=26 rings whose
# composed arm was re-measured by run_depthopt.sh (sets 29, 30, 31), with the same binary, so
# that throughput ratios are taken within one session. Sequential.
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOGDIR=${LOGDIR:-$HERE/../logs/e2e_depthopt}; mkdir -p "$LOGDIR"
ARTIFACT=${ARTIFACT:-$HERE/../../release/symmetry-graded-bgv}
FATBOOT=${FATBOOT:-$HERE/../depthopt/driver_build/fatboot}
[ -x "$FATBOOT" ] || { echo "driver not found: $FATBOOT" >&2; exit 1; }
S=$ARTIFACT/newexp/sets128.tsv
cd "$ARTIFACT" || exit 1
unset HELIB_COMPOSED_DEPTHOPT
for want in 29 30 31; do
  while IFS=$'\t' read -r idx p pm m q1 q2 d ns bits aux4 aux6 arms; do
    [[ "$idx" =~ ^# ]] && continue
    [ "$idx" = "$want" ] || continue
    export HELIB_ZZX_CACHE_DIR=$ARTIFACT/newexp/cache/i${idx}; mkdir -p "$HELIB_ZZX_CACHE_DIR"
    for MODE in BASELINE ORDER4; do
      . newexp/arms.sh
      EOUT=$LOGDIR/set${idx}_p${p}_h26_${MODE}_ref.log
      echo "########## SET $idx p=$p m=$m d=$d :: $MODE :: aux=$AUX :: reference :: h=26 :: $(date '+%F %T') ##########" >> "$EOUT"
      /usr/bin/time -f "WALL=%e s MAXRSS=%M kB" timeout "${TIMEOUT:-5400}" \
        "$FATBOOT" i=$idx h=26 t=-1 newbts=1 newks=1 thick=0 repeat=1 >> "$EOUT" 2>&1
      echo "exit=$? ($MODE reference)" >> "$EOUT"
    done
  done < "$S"
done
echo "REF DONE $(date '+%F %T')" >> "$LOGDIR/done.log"
