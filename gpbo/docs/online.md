# Online COMSOL setup

The supplied adapter is an executable interface, not a self-contained battery model. Use an actual `.mph` project, its true parameter names, and scalar expressions evaluated at the intended operating point. The adapter follows the [MPh model API](https://mph.readthedocs.io/en/stable/api/mph.Model.html).

The candidate CSV needs `depth_mm`, `utilization`, and every geometry column configured under `parameters`. Columns ending in `_mm` must be mapped with unit `mm`; convert source geometry into millimetres before evaluation. Width and spacing are retained as geometry metadata for the solver; the GP learns from depth/utilization. No inverse formula is inferred from utilization.

Each output expression has an explicit `unit`:

| Output key | Meaning | Unit |
|---|---|---|
| discharge_v | discharge voltage at the target operating point | V |
| charge_v | charge voltage at the target operating point | V |
| current_a | total cell current, not current density | A |
| pumping_w | total pumping power under the declared convention | W |

The objective is 100 × (discharge_v × current_a − pumping_w) / (charge_v × current_a + pumping_w). It uses one pumping-power value for the matched charge/discharge convention. A current-density input must first be converted using the actual active area in the model expression. A pressure-flow calculation requires the model's total-flow and pump-efficiency convention; the adapter does not assume unit efficiency.

Optional `dataset`, `inner` and `outer` fields select the relevant solution. The evaluated result must contain exactly one finite scalar per output; arrays are rejected instead of averaged. `study: null` runs all configured studies according to MPh. Select the actual named study where appropriate.

`--check-config` performs local preflight without importing MPh or launching COMSOL. A successful preflight checks structure and scalar inputs, not model physics, parameter existence inside the model, mesh adequacy or convergence. During execution, build/mesh/solve/evaluate exceptions and invalid outputs are recorded and raised. Successful rows are recorded in `evaluations.jsonl`; checkpoint state retains pending candidates. Checkpoints use a temporary file and atomic replacement so a failed replacement preserves the previous file. `--resume` reuses a success only if the model/configuration fingerprint and configured geometry match.

This release has been checked with mocked MPh interfaces for units, arrays, invalid values and cache identity. It has not been tested against the original battery model. Replace all `REPLACE_...` fields and populate the empty candidate template with real geometry before running a prospective campaign.
