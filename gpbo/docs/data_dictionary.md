# Data dictionary and provenance

`data/raw/two_variables.csv` is a byte-preserving rename of the supplied two-variable CSV. It contains `channel_depth`, `Carbon cloth utilization rate`, and `pump_base_voltage_efficiency`. The model uses depth in mm, supplied dimensionless utilization, and archived efficiency in percent. `record_id` is assigned from 1 in source order; the CSV file line is record_id+1.

`data/raw/cumulative_efficiencies.tsv` is the original GBK-encoded, tab-separated response table. Its final snapshot contains the same response multiset as the 400-row archive. It contains no descriptors and cannot independently verify geometry-response pairings or acquisition order.

`reference/results/candidate_pool_400.csv` stores the independently shuffled pool. `candidate_index` is zero-based within that pool. The `coordinate_means` protocol uses `grouped_coordinates_329.csv` instead; `without_record_400` uses its separate 399-row pool in `reference/audit/`. These indices must not be confused with source record IDs.

The original three protocols contain 400 complete optimizer runs and 66,000 queries. The boundary influence diagnostic adds 100 runs and 12,000 queries. Each query is a stored response revealed after selection. `per_run_metrics.csv` includes right-censored target times and budget-averaged regret. `v4_trapezoidal_regret_area_pp`, where present, is historical and is not used for current conclusions. Runtime is a machine-dependent measurement.

`grouped_oof_predictions.csv` contains 4,000 held-out predictions across ten models. GP `predictive_std_pp` includes observation noise. `exact_two_feature_shap.csv` contains a baseline, full-data model prediction and two exact contributions for each source record. Their sum is checked numerically.

The archive has 329 exact descriptor pairs, including 25 duplicated pairs occupied by 96 records. The largest shared-coordinate response range is 1.855968 percentage points. Records 398–400 are isolated high-response cases; their GP held-out errors are approximately 4.826, 4.402 and 4.279 points. Records 7 and 8 have different utilization values but exactly the same efficiency. None of these records is deleted from the primary analysis or declared erroneous solely from these patterns.

The explicit utilization formula, complete per-record width/spacing metadata, model files, convergence logs and field exports are not included in the available source evidence. The archive can therefore support reproducible numerical replay but cannot, by itself, establish the physical origin of duplicate-response dispersion or validate all original simulations. The best recovered value is the finite-pool maximum, not a newly discovered continuous-space or experimental optimum.
