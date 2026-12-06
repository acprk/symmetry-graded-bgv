#!/usr/bin/env bash
# EUROCRYPT'27 #699 rebuttal: faster replacement of run_depthopt3.sh for the remaining h=12 rings.
# Same binary, driver flags and logs as run_depthopt3.sh.  Per ring only the three runs that the
# corrected-code table needs: BASELINE, the selected scalar filter, and the composed evaluator
# with HELIB_COMPOSED_DEPTHOPT=1.  The submitted-code column (flag off) is not re-run here: it was
# measured for the submission, and the control of run_depthopt.sh reproduced its capacity to
# within 4 bits on eight rings.  For rings where both orders exist the selected order of the
# paper is used (order six for set 22, order four for sets 23-25).
# A run whose log already holds a WALL= line is skipped, so the queue can take over from
# run_depthopt3.sh.  The driver is single-threaded; two such queues run side by side on
# disjoint sets (usage: run_depthopt4.sh QUEUE_NAME set set ...), each ring staying within one
# queue so that the ratios of a ring are taken under the same load.
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOGDIR=${LOGDIR:-$HERE/../logs/e2e_depthopt}; mkdir -p "$LOGDIR"
ARTIFACT=${ARTIFACT:-$HERE/../../release/symmetry-graded-bgv}
FATBOOT=${FATBOOT:-$HERE/../depthopt/driver_build/fatboot}
[ -x "$FATBOOT" ] || { echo "driver not found: $FATBOOT" >&2; exit 1; }
QN=$1; shift
DONE=$LOGDIR/done4_$QN.log
S=$ARTIFACT/newexp/sets.tsv
HW=12
echo "START $QN sets=$* $(date '+%F %T')" >> "$DONE"
cd "$ARTIFACT" || exit 1
for want in "$@"; do
  # do not start a ring while a run of the old queue on the same ring is still going
  while pgrep -f "fatboot i=$want h=$HW " >/dev/null; do sleep 30; done
  while IFS=$'\t' read -r idx p pm m q1 q2 d ns bits aux4 aux6 arms; do
    [[ "$idx" =~ ^# ]] && continue
    [ "$idx" = "$want" ] || continue
    export HELIB_ZZX_CACHE_DIR=$ARTIFACT/newexp/cache/i${idx}; mkdir -p "$HELIB_ZZX_CACHE_DIR"
    if [ "$aux4" = "-" ] || [ "$idx" = 22 ]; then ORD=ORDER6; else ORD=ORDER4; fi
    for MODE in BASELINE $ORD ${ORD}_COMPOSED; do
      . newexp/arms.sh
      case "$MODE" in
        *COMPOSED) export HELIB_COMPOSED_DEPTHOPT=1; EOUT=$LOGDIR/set${idx}_p${p}_h${HW}_${MODE}_opt1.log; TAG=1 ;;
        *)         unset HELIB_COMPOSED_DEPTHOPT;    EOUT=$LOGDIR/set${idx}_p${p}_h${HW}_${MODE}_ref.log;  TAG=ref ;;
      esac
      if grep -q "^WALL=" "$EOUT" 2>/dev/null; then
        echo "skip $idx $MODE (already measured)" >> "$DONE"; continue
      fi
      echo "########## SET $idx p=$p m=$m d=$d :: $MODE :: aux=$AUX :: depthopt=$TAG :: h=$HW :: queue=$QN :: $(date '+%F %T') ##########" >> "$EOUT"
      /usr/bin/time -f "WALL=%e s MAXRSS=%M kB" timeout "${TIMEOUT:-5400}" \
        "$FATBOOT" i=$idx h=$HW t=-1 newbts=1 newks=1 thick=0 repeat=1 >> "$EOUT" 2>&1
      echo "exit=$? ($MODE depthopt=$TAG)" >> "$EOUT"
    done
    echo "SET_DONE $idx $(date '+%F %T')" >> "$DONE"
  done < "$S"
done
echo "ALL DONE $QN $(date '+%F %T')" >> "$DONE"
