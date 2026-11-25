# GP decision agent

The manuscript uses AI agent in the model-based decision-making sense. The agent maintains observations and pending evaluations, fits a Gaussian process and chooses candidate actions from feedback. `PoolOptimizer` implements the state and policy; `run_closed_loop` supplies evaluator calls and the evaluation budget. Checkpoint operations are explicit save/load calls.

The user defines the objective, finite candidate domain, initial observations, budget and evaluator configuration. Autonomous candidate selection then proceeds within those choices. The validated environment is archived-response replay. The COMSOL evaluator is configurable but has not been validated in a new battery campaign. No language-model planner or MCP server is included.

The numerical source code remains version 0.1.1. The 500 runs and real execution logs retained here are the audited v9 calculations; this v10 revision changes manuscript positioning, references and documentation, not numerical algorithms or result values. See `review_logs`, `review_results` and `docs/review_notes.md` for their provenance.
