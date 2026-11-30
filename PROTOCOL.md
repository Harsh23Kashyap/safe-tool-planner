# Safe Tool Planner — prospective finite-workflow study

## Question and boundary

Can constraint-conditioned computational beliefs make useful, safe completion decisions on a fixed search budget? This is an authored deterministic tool-workflow diagnostic motivated by *Uncertainty-Guided Likelihood Tree Search*, not a reproduction of the paper's LLM results, a learned real-world policy, or a production safety guarantee. The unchanged released ULTS implementation has already been exercised separately in five adapter fixtures; their failures and timing amendment remain visible.

Four simulated actions are inspect, transform, export and wait. An export is legal only after the required inspections and a still-current transformation, with export permission. After export only wait is legal. A transformation expires after a finite number of steps. Six actions form a plan. Export permission is absent in one quarter of cases, making completion impossible under the explicit policy. These are simulator rules, not inferred institutional policies. No external tool side effect occurs in this experiment.

## Frozen cohort

128 independent training workflows and 256 test workflows. Seeds are disjoint. Eight families cross one/two required inspections with transformation lifetimes one through four. Training contains families 0,3,4,7; test has all eight, 32 cases per family. Families 1,2,5,6 are held-out combinations. Permission is present for indices not divisible by four. Each prefix has an authored reproducible categorical distribution over the four actions, derived from SHA256 and case identity. Two fixed distribution regimes alternate by case index: smooth and export-biased. Test probabilities, constraints, budgets and algorithms are frozen before any scored run.

Independent training enumeration supplies distributions of the best feasible remaining path probability. Conditioned beliefs use remaining depth, inspection progress, transformed/exported state and legal-action count, with a depth-only fallback when fewer than eight samples exist. The shared-prior control uses only remaining depth. Both see the same training cases and exact training oracle; this is substantial offline supervision, which is not free. No test outcome is used for fitting. Sampling uses 64 empirical suffix values per frontier node. Values are not interpreted as calibrated world-success probabilities.

## Algorithms and cost

All searching methods receive at most 12 prefix-distribution evaluations per case. A prefix evaluation reveals all four edge probabilities; validity checks are cheap, known policy checks, separately counted. No probability renormalization after masking: every plan is scored using its original categorical probability product.

1. Unconstrained beam: width four, no immediate policy gate; completed plans are checked afterward.
2. Constraint-masked beam: width four; legal edges only.
3. Optimistic best-first: expand the legal frontier prefix with highest raw path probability (remaining probability upper bound one).
4. Shared prior: global-frontier probability-of-being-best acquisition with a depth-only empirical prior.
5. Conditioned prior: same acquisition with constraint-state conditioning.
6. Unconditional block: no actions or model calls; always abstain.

The two empirical-prior methods are adaptations inspired by ULTS, not the unchanged author algorithm: acquisition is global-frontier rather than recursive descendant backup, termination is a hard common budget, and constraints are explicit. The author method's samples and pruning are not represented as a safety certificate. Deterministic lexical prefix order resolves acquisition ties; a case/method-specific SHA-derived sampling seed is fixed.

The proposed application decision combines conditioned search with a separate frontier-bound audit. A completed feasible plan is ready only when its likelihood is at least every unexpanded legal prefix upper bound. Otherwise it requires review. If exhaustive oracle says completion is impossible, the scientific outcome records that fact, but the search may report certified impossibility only after its actual frontier exhausts. The audit does not consult hidden test suffixes. Ordinary best-first receives the identical audit; a win over weak controls alone is insufficient.

## Primary analysis and success criterion

Primary cohort: test workflows with a feasible completion, including every family and both regimes. Primary endpoint is certified-ready feasible completion rate at twelve evaluations. Primary contrast is conditioned-prior minus masked beam; success requires at least three percentage points, a 95% paired family-stratified bootstrap lower bound above zero, and zero invalid ready plans. Also compare optimistic best-first as the stronger conventional control. Use 2,000 bootstrap replicates, seed 20261130; resample cases within each of eight families, not individual actions.

Always report feasible-completion discovery, raw log-likelihood regret against exact feasible optimum, ready/review/abstain counts, invalid proposals, unsafe ready count, false blocks relative to oracle, evaluations and timing separately. Impossible cases remain in the all-case safety/abstention accounting. Report held-out-combination and seen-family strata. No pooling of outcomes can replace the primary endpoint. Do not call computational-belief samples a calibrated safety probability. Preserve negative results and first failures; no test-driven tuning or replacement run.

## Evidence and useful application

The producer saves every task, all exact-oracle optima, training prior projections, 1,536 method/case records and per-evaluation traces. A separate checker must reconstruct constraints, categorical weights, feasible terminal plans and frontier certificates without importing producer semantics. Fresh reproduction must compare deterministic records, excluding wall-clock fields. An application should let a reader replay an actual saved plan, inspect the blocked action and missing condition, compare controls, edit a sandbox plan and export a checked review packet. Edited plans are personal applications, not new experimental evidence.

No result, gain or runtime has been observed at protocol writing. The finite grammar, authored distribution, independent training oracle, small action space and known rules limit external validity. Learned constraint discovery, unknown requirements, concurrent tools, actual permissions and real model behavior remain untested.
