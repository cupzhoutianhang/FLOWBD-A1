# Computational methods

The predictor receives depth and supplied utilization only. Source record IDs identify rows and are never model inputs. The response-sorted source is independently shuffled with pandas seed 20261110. Initial subsets use NumPy seed `30000 + seed`; policy tie breaking uses `seed`. Paired methods receive identical initial records.

## Gaussian process and acquisitions

The covariance is a constant-amplitude ARD Matérn 5/2 kernel plus white noise. Candidate descriptors are min–max scaled using known pool coordinates; output mean and population SD are calculated from currently revealed responses only. Kernel bounds in standardized coordinates are 0.01–100 for amplitude, 0.02–5 for each length scale and 1e-5–0.5 for white-noise variance. Diagonal jitter is 1e-8. There are no random optimizer restarts. Log marginal likelihood is optimized before adaptive batches 1, 5, 9 and so on; other asks reuse kernel parameters.

The acquisition uses latent posterior covariance after removing prediction white noise. GP-UCB uses kappa=2. GP-EI uses improvement offset xi=0.01 percentage points. GP-AL uses latent SD and GP-greedy uses the mean. Numerically equal maxima are resolved by seeded random choice. Posterior-mean fantasies keep the mean fixed and update covariance sequentially within a batch, including fitted noise in the conditioning denominator. This is a greedy batch approximation.

## Evaluation interface

1. Validate candidate coordinates and initial IDs before evaluation.
2. Evaluate the shared initial subset and record only those responses.
3. Fit/update the GP from revealed observations.
4. Select an unobserved batch using the requested acquisition.
5. Evaluate the selected IDs and validate returned finite scalars.
6. Append observations and repeat until the budget or candidate pool is exhausted.

The archive evaluator returns stored source responses. The online evaluator calls a configured model. Surrogate predictions never substitute for oracle responses. Online failures are logged and raised; failed responses are not replaced by a penalty or pseudo-observation. A checkpoint is written before the expensive evaluation and after completed observations. Resume can reuse successful rows in an interrupted batch after checking model/configuration and geometry fingerprints. There is no automatic solver-retry policy.

## Validation and metrics

Five-fold GroupKFold uses shuffle=True and seed 20261110. Exact descriptor pairs remain in one fold, and all ten fixed regressors share the same folds. Input and output transformations in prediction validation are fitted on the training fold only. GP observation-predictive intervals include fitted white noise; acquisition SD excludes it. The ranking is descriptive for these fixed models and folds, without nested hyperparameter search or a universal model-superiority claim.

Best-so-far values change only at completed batches. Simple regret is the pool maximum minus that best value. Budget-averaged regret integrates the left endpoint regret over each batch interval and divides by the budget span after initialization. Failed target recoveries are right-censored. A conditional median among successful random-search runs is not comparable to an unconditional median. Seed variation refers to allocation on this fixed archive, not repeated physical experiments.

The coordinate-mean protocol changes the target and evaluation unit. Removing record 400 is a post-hoc influence diagnostic; the 400-record analysis remains primary. Attribution uses a separate full-data GP and exact two-feature interventional Shapley values with a fixed 100-row background; it is not a causal sensitivity calculation.
