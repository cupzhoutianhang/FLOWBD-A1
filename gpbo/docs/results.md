# Reference results

These tables are recomputed from the included frozen result files. They describe archived-response replay, not new COMSOL experiments.

## Main protocol

40 paired seeds; 20 initial observations; batch size 5; budget 120, including initialization.

| Policy | Exact recovery | Within 0.05 pp | Unconditional median count | Median budget-averaged regret (pp) |
| --- | --- | --- | --- | --- |
| Random | 12/40 | 26/40 | Not reached | 0.138844 |
| GP-greedy | 39/40 | 40/40 | 95 | 0.058215 |
| GP-AL | 40/40 | 40/40 | 25 | 0.024346 |
| GP-UCB | 40/40 | 40/40 | 32.5 | 0.024797 |
| GP-EI | 40/40 | 40/40 | 30 | 0.024346 |

Budget-limited runs remain censored. The random-search conditional median stored in a source summary is not used as an unconditional time-to-target comparison.

## Grouped validation

| Model | OOF RMSE (pp) | OOF MAE (pp) | OOF R² |
| --- | --- | --- | --- |
| GP | 0.736833 | 0.419578 | 0.890557 |
| GB | 0.781229 | 0.408875 | 0.876971 |
| RF | 0.802798 | 0.401579 | 0.870084 |
| SVR | 0.814305 | 0.514205 | 0.866333 |
| AdaBoost | 0.838009 | 0.489725 | 0.858437 |
| kNN | 0.855374 | 0.510157 | 0.852510 |
| DT | 0.895141 | 0.460243 | 0.838477 |
| Lasso | 1.064014 | 0.571848 | 0.771784 |
| Elastic net | 1.064453 | 0.573455 | 0.771596 |
| Ridge | 1.064934 | 0.571469 | 0.771390 |

Nominal 95% observation-predictive coverage is 379/400 (94.75%). This aggregate statistic coexists with held-out errors of 4.826, 4.402 and 4.279 pp for the three highest-response records.

## Paired regret effect

| Method | Median Random minus method (pp) | Bootstrap 95% lower | Bootstrap 95% upper |
| --- | --- | --- | --- |
| GP-AL | 0.107691 | 0.056404 | 0.213181 |
| GP-greedy | 0.051599 | 0.011724 | 0.150078 |
| GP-EI | 0.105304 | 0.055411 | 0.212188 |
| GP-UCB | 0.099138 | 0.050497 | 0.207225 |

Intervals use 10,000 paired-seed bootstrap resamples on the fixed archive.

## Influence diagnostic

| Method | Runs | Exact recovery | Within 0.05 pp |
| --- | --- | --- | --- |
| GP-AL | 20 | 100% | 100% |
| GP-EI | 20 | 100% | 100% |
| GP-UCB | 20 | 95% | 100% |
| GP-greedy | 20 | 95% | 100% |
| Random | 20 | 25% | 70% |

Only record 400 is omitted in this post-hoc 399-record diagnostic. Its target becomes 78.7351%; it is not a correction of the primary source data.
