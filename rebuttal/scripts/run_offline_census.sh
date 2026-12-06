#!/usr/bin/env bash
# Offline (plaintext) census: coset vs. sparse correction under the relaxed criterion,
# and the strict target of Zhao et al., on the order-four parameter sets of tab:params.
#   args of coset_vs_correction.py: p A B r d ntrials seed
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT=$HERE/../rebuttal_ec27/logs/offline_census.log
mkdir -p "$(dirname "$OUT")"; : > "$OUT"
run(){ echo "########## $1" >>"$OUT"; shift
       /usr/bin/python3 "$HERE/coset_vs_correction.py" "$@" >>"$OUT" 2>&1; echo "" >>"$OUT"; }
run "set V     p=65537 d=18 h=12" 65537 256 17 4 18 6000 1
run "80-B      p=2521  d=18 h=12"  2521  71 17 4 18 6000 1
run "80-C      p=13457 d=7  h=12" 13457 116 17 4  7 6000 1
run "128-A     p=8101  d=8  h=26"  8101  90 24 4  8 6000 1
run "128-B     p=14401 d=10 h=26" 14401 120 24 4 10 6000 1
run "128-C     p=2917  d=4  h=26"  2917  54 24 4  4 6000 1
echo "ALL DONE" >>"$OUT"
