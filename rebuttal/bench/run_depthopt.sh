#!/usr/bin/env bash
# EUROCRYPT'27 #699 rebuttal: effect of a depth-optimal evaluation of the inner polynomial C in the
# composed evaluator (HELIB_COMPOSED_DEPTHOPT=1: binary splitting over the giant steps instead of
# the Horner chain of the submission). One binary, built from rebuttal_ec27/depthopt; each ring
# runs its composed arm twice, flag off (control, the submitted evaluation) and flag on.
# End-to-end thin bootstrapping, same flags as newexp/run_batch.sh. Sequential.
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOGDIR=${LOGDIR:-$HERE/../logs/e2e_depthopt}; mkdir -p "$LOGDIR"
ARTIFACT=${ARTIFACT:-$HERE/../../release/symmetry-graded-bgv}
FATBOOT=${FATBOOT:-$HERE/../depthopt/driver_build/fatboot}
[ -x "$FATBOOT" ] || { echo "driver not found: $FATBOOT" >&2; exit 1; }

one(){ # tsv hw idx mode
  local tsv=$1 HW=$2 want=$3 MODE=$4
  cd "$ARTIFACT" || return 1
  while IFS=$'\t' read -r idx p pm m q1 q2 d ns bits aux4 aux6 arms; do
    [[ "$idx" =~ ^# ]] && continue
    [ "$idx" = "$want" ] || continue
    export HELIB_ZZX_CACHE_DIR=$ARTIFACT/newexp/cache/i${idx}; mkdir -p "$HELIB_ZZX_CACHE_DIR"
    . newexp/arms.sh
    for OPT in 0 1; do
      local EOUT=$LOGDIR/set${idx}_p${p}_h${HW}_${MODE}_opt${OPT}.log
      export HELIB_COMPOSED_DEPTHOPT=$OPT
      echo "########## SET $idx p=$p m=$m d=$d :: $MODE :: aux=$AUX :: depthopt=$OPT :: h=$HW :: $(date '+%F %T') ##########" >> "$EOUT"
      /usr/bin/time -f "WALL=%e s MAXRSS=%M kB" timeout "${TIMEOUT:-5400}" \
        "$FATBOOT" i=$idx h=$HW t=-1 newbts=1 newks=1 thick=0 repeat=1 >> "$EOUT" 2>&1
      echo "exit=$? ($MODE depthopt=$OPT)" >> "$EOUT"
    done
  done < "$tsv"
  cd "$HERE" || return 1
}

C=$ARTIFACT/newexp/cases.tsv
S=$ARTIFACT/newexp/sets128.tsv
one "$C" 12 3  ORDER6_COMPOSED
one "$C" 12 4  ORDER4_COMPOSED
one "$S" 26 32 ORDER4_COMPOSED
one "$S" 26 33 ORDER4_COMPOSED
one "$S" 26 29 ORDER4_COMPOSED
one "$S" 26 30 ORDER4_COMPOSED
one "$S" 26 31 ORDER4_COMPOSED
echo "ALL DONE $(date '+%F %T')" >> "$LOGDIR/done.log"
