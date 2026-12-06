#!/usr/bin/env bash
# EUROCRYPT'27 #699 rebuttal: corrected-code (HELIB_COMPOSED_DEPTHOPT=1) re-measurement of the
# fifteen h=12 rings of newexp/sets.tsv that run_depthopt.sh did not cover (sets 14-28).
# One binary (rebuttal_ec27/depthopt), one session per ring: BASELINE, the scalar-filter arm(s),
# and each composed arm twice (flag off = submitted evaluation, flag on = corrected).
# End-to-end thin bootstrapping, same flags as newexp/run_batch.sh. Sequential.
# Waits for the sixth bench queue (rebuttal_m16_v7.log) to finish first, so that only one
# 8-thread job runs at a time.
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOGDIR=${LOGDIR:-$HERE/../logs/e2e_depthopt}; mkdir -p "$LOGDIR"
ARTIFACT=${ARTIFACT:-$HERE/../../release/symmetry-graded-bgv}
FATBOOT=${FATBOOT:-$HERE/../depthopt/driver_build/fatboot}
PREV=${PREV:-$HERE/../logs/rebuttal_m16_v7.log}
[ -x "$FATBOOT" ] || { echo "driver not found: $FATBOOT" >&2; exit 1; }

until grep -q "^ALL DONE" "$PREV" 2>/dev/null; do sleep 60; done
echo "START $(date '+%F %T')" >> "$LOGDIR/done3.log"

S=$ARTIFACT/newexp/sets.tsv
HW=12
cd "$ARTIFACT" || exit 1
for want in ${SETS:-14 15 16 17 18 19 20 21 22 23 24 25 26 27 28}; do
  while IFS=$'\t' read -r idx p pm m q1 q2 d ns bits aux4 aux6 arms; do
    [[ "$idx" =~ ^# ]] && continue
    [ "$idx" = "$want" ] || continue
    export HELIB_ZZX_CACHE_DIR=$ARTIFACT/newexp/cache/i${idx}; mkdir -p "$HELIB_ZZX_CACHE_DIR"
    IFS=',' read -ra ARMS <<< "$arms"
    for MODE in "${ARMS[@]}"; do
      [ "$MODE" = NORMONLY ] && continue
      . newexp/arms.sh
      case "$MODE" in
        *COMPOSED) OPTS="0 1" ;;
        *)         OPTS="ref" ;;
      esac
      for OPT in $OPTS; do
        if [ "$OPT" = ref ]; then
          unset HELIB_COMPOSED_DEPTHOPT
          EOUT=$LOGDIR/set${idx}_p${p}_h${HW}_${MODE}_ref.log
        else
          export HELIB_COMPOSED_DEPTHOPT=$OPT
          EOUT=$LOGDIR/set${idx}_p${p}_h${HW}_${MODE}_opt${OPT}.log
        fi
        echo "########## SET $idx p=$p m=$m d=$d :: $MODE :: aux=$AUX :: depthopt=$OPT :: h=$HW :: $(date '+%F %T') ##########" >> "$EOUT"
        /usr/bin/time -f "WALL=%e s MAXRSS=%M kB" timeout "${TIMEOUT:-5400}" \
          "$FATBOOT" i=$idx h=$HW t=-1 newbts=1 newks=1 thick=0 repeat=1 >> "$EOUT" 2>&1
        echo "exit=$? ($MODE depthopt=$OPT)" >> "$EOUT"
      done
    done
    echo "SET_DONE $idx $(date '+%F %T')" >> "$LOGDIR/done3.log"
  done < "$S"
done
echo "ALL DONE $(date '+%F %T')" >> "$LOGDIR/done3.log"
