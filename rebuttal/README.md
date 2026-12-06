# Material added for the author response

This directory holds the code, scripts and raw logs behind the measurements of the author response and
its supplement. Local paths in scripts and logs are replaced by `${SG_ROOT}` (scripts) or `<ROOT>` (logs);
set `SG_ROOT` to the checkout before running a script.

## Layout

| Path | Content |
|---|---|
| `depthopt/extractDigits.cpp` | Composed evaluator with the optimized evaluation of the inner polynomial: the giant steps are combined by binary recursion. It is enabled by `HELIB_COMPOSED_DEPTHOPT=1`; without the flag the file evaluates as in the submission (Horner chain). |
| `depthopt/depthopt_extractDigits.patch` | The same change as a patch against `ours/src/extractDigits.cpp`. |
| `bench/bench_m16.cpp`, `bench/CMakeLists.txt` | Stage-level harness: coset, the decomposition f = a(X) prod h_i + g with a sparse g, and the shifted cosets at r = 1, 2, on the same ring, key and ciphertexts. |
| `bench/run_rebuttal*.sh` | Queues of the stage-level harness. |
| `bench/run_depthopt*.sh` | End-to-end thin bootstrapping with the submitted and the optimized evaluation (one binary, flag off/on). |
| `scripts/` | Scripts that turn the logs into the tables of the supplement, and the offline censuses. |
| `logs/` | Raw logs. |

## Supplement section to files

| Supplement | Logs | Script |
|---|---|---|
| Sect. 2.2, coset against the correction polynomial (folded polynomial) | `logs/rebuttal_m16*.log` | `scripts/rebuttal_means.py`, `scripts/coset_vs_correction.py` |
| Sect. 2.3, decomposition on the unfolded polynomial, r = 1, 2, 6 | `logs/rebuttal_m16*.log` | `scripts/rebuttal_means.py` |
| Sect. 2.4, relaxed criterion with the correction polynomial | `logs/offline_census.log`, `logs/offline_census_80B_rerun.log` | `scripts/run_offline_census.sh` |
| Sect. 2.5, orders r = 1, 2 and the hypotheses of the shifted cosets | `logs/hyp_cert_shift.log` | `scripts/r2_shift_census.py`, `scripts/r2_shift_check.py`, `scripts/hyp_cert_shift.py` |
| Sect. 3.1, capacity and throughput on all 22 rings | `logs/e2e_depthopt/`, `logs/e2e/` | `scripts/depthopt_table22.py`, `scripts/depthopt_table.py`, `scripts/throughput_table.py` |
| Sect. 3.2, exhaustive census of the cosets | `logs/census_full/` | `scripts/full_pencil_census.py` |

## Log names in `logs/e2e_depthopt/`

`set{idx}_p{p}_h{h}_{MODE}_{tag}.log`, where `MODE` is `BASELINE`, `ORDER4`, `ORDER6`, `ORDER4_COMPOSED` or
`ORDER6_COMPOSED`, and `tag` is `ref` (baseline and scalar filter), `opt0` (composed, submitted evaluation) or
`opt1` (composed, optimized evaluation). Every run is a complete thin bootstrapping and ends with HElib's
all-slot check (`everything ok`).

    python3 scripts/depthopt_table22.py logs/e2e_depthopt

prints, per ring, the extraction bits, the remaining capacity, the total time and the throughput relative to
the baseline. For sets 3, 4, 32 and 33 the baseline and the scalar filter are the re-runs in `logs/e2e/`;
`scripts/depthopt_table.py` combines the two.

## Build of the optimized evaluator

Apply `ours/apply_all.sh` as described in `ours/README.md`, then replace `src/extractDigits.cpp` by
`depthopt/extractDigits.cpp` (or apply the patch) and rebuild HElib and `ours/fatboot-driver`.
