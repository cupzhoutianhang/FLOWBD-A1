# FLOWBD GP Bayesian Optimization Example

An executable companion for two-descriptor flow-field design using Gaussian-process active learning and Bayesian optimization. The included numerical example uses **400 unchanged archived responses**. It does not run COMSOL or create new simulated efficiencies.

![Flow-cell structure and adaptive evaluation architecture](docs/architecture.png)

## Quick start

This code is the `gpbo/` directory of [FLOWBD-A1](https://github.com/cupzhoutianhang/FLOWBD-A1). Use Python 3.12 in a virtual environment and run all commands from `gpbo/`:

```bash
git clone https://github.com/cupzhoutianhang/FLOWBD-A1.git
cd FLOWBD-A1/gpbo
python -m pip install -r requirements-lock.txt
python -m pip install -e ".[plots]"
python examples/replay.py --method GP-EI --seed 0 --plot
python examples/verify_reference.py
python -m unittest discover -s tests -v
```

The demo saves a query log, completed-batch history, optimizer checkpoint, summary and optional step plot under `generated/demo/`. It uses 20 initial observations, batches of five and a budget of 120. An evaluator reveals responses only after selection; the archive maximum is used afterward for scoring.

## Reproduce the comparisons

```bash
python examples/validate_models.py
python examples/analyze_surrogate.py
python examples/benchmark.py --protocol main --seeds 40 --workers 3
python examples/benchmark.py --protocol large_initialization --seeds 20
python examples/benchmark.py --protocol coordinate_means --seeds 20
python examples/benchmark.py --protocol without_record_400 --seeds 20
```

All five policies use the same initial candidates for a given seed. `GP-AL` maximizes posterior SD, `GP-greedy` the mean, `GP-EI` expected improvement and `GP-UCB` mean plus twice the latent SD. Random search samples without replacement. The engine uses greedy posterior-mean fantasies for batches, not joint qEI.

On the primary archive benchmark, GP-EI, GP-UCB and GP-AL find the pool maximum in 40/40 runs; random search does so in 12/40. Grouped GP validation gives RMSE 0.736833 percentage points and R² 0.890557. These are archive-specific results. See [complete reference results](docs/results.md) and [method details](docs/methods.md).

## Connect a real COMSOL model

```bash
python -m pip install -e ".[comsol]"
python examples/online_comsol.py actual_candidates.csv actual_config.json --check-config
python examples/online_comsol.py actual_candidates.csv actual_config.json --output generated/online
python examples/online_comsol.py actual_candidates.csv actual_config.json --output generated/online --resume
```

Start with `configs/comsol.example.json` and `configs/candidates.template.csv`. They are templates that deliberately require actual model-specific values. `--check-config` checks the supplied model path, feature/geometry columns, parameter mappings and scalar units before starting COMSOL. It does not validate the physical model. See [online setup](docs/online.md).

The online adapter specifies voltage in V, cell current in A and total pumping power in W, rejects ambiguous arrays and nonfinite responses, logs each solve, and caches successful results for interrupted-batch recovery. MPh and a licensed COMSOL installation are optional and are not needed for the archive example. Interface tests use mocks; no real COMSOL campaign is claimed here.

## Data and interpretation

Depth and supplied carbon-cloth utilization are model features. Utilization combines width and spacing; its exact defining formula is not available in the supplied archive and is not guessed. Online candidates must retain their actual geometry metadata.

The 400 records contain 329 exact descriptor pairs. Twenty-five pairs contain 96 records with different responses, and the isolated high-response records have substantial held-out errors. The raw values are retained. Numerical consistency checks cannot independently certify original geometry-response mappings, solver convergence or physical validity. See [data dictionary and limitations](docs/data_dictionary.md).

`reference/` contains frozen numerical results for independent checking. `generated/` contains newly generated local outputs and is ignored by Git. The manuscript draft and original physical-field raster images are not included in this example repository.

## Folder layout by function

| Folder | Function |
|---|---|
| `src/flowbd_bo/` | Agent core: GP model, EI/UCB/AL/greedy acquisition, batch fantasies, persistent optimizer state, archived and COMSOL evaluators, validation and replay engine |
| `examples/` | Entry scripts: single replay, four benchmark protocols, ten-model validation, GP/Shapley analysis, online COMSOL run, full review rerun and reference checks |
| `configs/` | Templates for an online COMSOL campaign (model path, parameter mapping, output units, candidate table) |
| `data/raw/` | Original 400-record scalar archive and cumulative response table |
| `reference/` | Frozen reference results: query histories, trajectories, grouped predictions, Shapley values and sensitivity/audit tables |
| `review_results/` | Saved numerical outputs of the recorded full review (500 runs, 78,000 queries) |
| `review_logs/` | Real stdout/stderr, execution manifests and output hashes of that review |
| `tests/` | Optimizer integrity tests and mocked COMSOL interface tests |
| `docs/` | Methods, agent architecture, data dictionary, online setup, reference results and manuscript claim checks |

Dependency versions are pinned in `requirements-lock.txt` for the tested numerical stack; this is a direct package pin set, not a platform-specific wheel lock. Execution time, optimizer floating-point details and rendering can vary across platforms. GitHub Actions runs the tests, reference checks and a short benchmark from `.github/workflows/gpbo.yml` at the FLOWBD-A1 root.

Released under the MIT License in the FLOWBD-A1 root `LICENSE`. Please cite the accompanying manuscript, "An AI Agent for Flow-Field Design through Active Learning and Bayesian Optimization" (in submission), when using this code or data.

## Reproduce the recorded review

```bash
python examples/run_review.py
```

This runs all 500 benchmark replays, ten-model validation, the descriptive GP/attribution analysis, the archive demo and software checks. `examples/verify_rerun.py` compares the new outputs with the frozen results by protocol, seed, policy and query order. File-level policy ordering and runtime values need not match.

`review_logs/` contains real stdout/stderr and an execution manifest with UTC times, durations, exit codes and output hashes. `review_results/` is the saved numerical output of the delivered review. Future executions write to `generated/`. These are Python archive-replay logs; they are not battery COMSOL solver logs. The packaged example calls the evaluator directly and does not include an MCP server or an executed end-to-end MCP/COMSOL campaign.

Version 0.1.1 rejects responses outside a pending batch, checks millimetre geometry units and replaces checkpoints atomically. These changes leave the acquisition calculations unchanged. See [review notes](docs/review_notes.md).

## AI agent terminology

The paper describes the existing GP state and decision loop as a model-based AI agent. See [agent architecture](docs/agent_architecture.md) for the implemented capabilities and validation scope. The v10 editorial revision leaves numerical source version 0.1.1 and the audited v9 execution results unchanged.
