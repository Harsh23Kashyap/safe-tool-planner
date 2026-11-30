# Safe Tool Planner: findings and limits

## What was tested

A finite workflow must inspect its input, transform a current version and export only with permission. The study asks how to find a useful feasible plan on twelve prefix evaluations, and whether that plan can be certified optimal. The source paper is *Uncertainty-Guided Likelihood Tree Search*, arXiv 2407.03951v3. Its full reading and a pinned released-code audit precede this work. The new algorithms are explicitly global-frontier adaptations, not an empirical reproduction of the authors' recursive ULTS implementation.

The workflow rules and categorical probabilities are authored. There are no language-model decisions, actual tool executions, learned unknown policies or production safety outcomes. Exact training suffix supervision is substantial offline information. The public demonstration should identify this scope before its results.

## Original prospective study: target missed

Protocol and deterministic inputs were committed at `6dd1296` before collection. First complete outputs were sealed at `c2f39b3` before analysis. There are 128 training workflows, 256 test workflows, six methods and 1,536 method/case records. Of the test cases, 192 have a feasible completion and 64 cannot export under the explicit permission rule.

The primary endpoint was certified-ready feasible completion at twelve evaluations. **Every method scored zero**, so conditioned search minus masked beam is 0 pp, with the registered within-family paired bootstrap interval [0,0] pp. The at-least-three-point criterion failed. No runtime or model-safety success follows from this null result.

Conditioned search found 185 feasible plans; shared prior found 141 and optimistic best-first 22. Both original beam methods found none. The fixed width-four beam exhausts twelve evaluations before reaching depth six. This makes the discovery comparison an inadequate strong-control result, and motivated the separately frozen follow-up below. It does not justify rewriting the first protocol or primary endpoint.

## Registered stronger-control follow-up

The follow-up was frozen at `30a1445` after inspecting the original findings, before scoring 256 new case identities. Outputs were sealed at `77f427f`. Training priors and workflow rules were unchanged; new IDs create disjoint categorical probability seeds. Three additional conventional controls were introduced, producing nine methods and 2,304 records. This follow-up is not independent confirmation of the original hypothesis.

| Method | Feasible discoveries /192 solvable | Certified optimal | Mean evaluations /256 cases | Mean log regret among discoveries |
|---|---:|---:|---:|---:|
| Conditioned prior |188|0|12|0.339|
| Shared prior |128|0|12|0.477|
| Width-two beam |124|0|11|0.573|
| Width-one beam |76|0|6|1.225|
| Goal-distance heuristic |192|0|12|2.631|
| Optimistic best-first |34|2|12|0.577|
| Original width-four masked beam |0|0|12|undefined|
| Original unconstrained beam |0|0|12|undefined|
| Unconditional block |0|0|0|undefined|

The registered follow-up discovery contrast against width-two beam is **+33.33 pp**, 95% within-family paired bootstrap interval **[27.08,39.58] pp**, 64 fixes and zero losses. Against goal-distance, conditioned search is **−2.08 pp**, interval **[−4.17,−0.52] pp**, zero fixes and four losses. Thus the proposed approach does not win completion against the strongest goal-directed control.

Regret is log optimal feasible likelihood minus log returned-plan likelihood, so lower is better. Its table means condition on each method discovering a plan and must not be treated as comparable population utility. A separately labeled post-hoc common-discovery audit restricts both conditioned and goal-distance methods to the same 188 cases: 0.339 versus 2.646 mean log regret. This describes a finite completion/likelihood tradeoff; likelihood is an authored preference, not measured real-world utility. Best-first alone certifies two optima. Zero unsafe-ready outcomes reflect known explicit rules and conservative checking, not robustness to unknown policies.

## Checks and first failures

The independent checker imports no producer semantics. It reconstructs case probabilities, policy feasibility, all exact test optima, every evaluated prefix, proposal legality and the complete unexpanded-prefix upper bound. It checked all 1,536 original and 2,304 follow-up records. Its stated scope does not independently reimplement prior fitting or acquisition. Fresh producer executions match all 3,840 deterministic records, excluding timing; original prior/cohort/oracle files also reproduce. All nine first-output file hashes and all frozen protocol/code/cohort hashes remain unchanged. The thirteen workflow/packet tests pass.

The unchanged author implementation at `13c624fdd7adee17c7c038e643a40d343cf234a8` was exercised separately. The first five diagnostic child processes timed out at ten seconds. A timing amendment and separate receipts preserve those outcomes; the cause was not proven. Four thirty-second search diagnostics then matched independent finite optima and actual model-call counts. A three-row empirical prior with sample size eight raises the expected shape ValueError. That is an input contract demonstrated on that fixture, not a claim that all empirical priors fail. Neither the paper's results nor its implementation were silently repaired.

## Application

`planner.py` creates and checks a versioned personal sandbox-plan packet. It binds the frozen case and original protocol hash, refuses extra fields, stale references, unknown actions and oversized plans, and identifies the first invalid step. A legal completion is explicitly distinct from an optimality certificate. It executes zero external actions and does not add personal edits to the scientific dataset. The website and browser/export parity checks are still pending; the technical package is not complete.

## What remains unsupported

The finite four-action grammar, known policies, synthetic distributions, six-step horizon and exact training oracle limit the inference. The held-out combinations are within this authored family. No constraint discovery, policy learning, real LLM improvement, unknown permissions, concurrent state change, crash tolerance, deployed agent safety or human usefulness is established. Bootstrap uncertainty is over authored cases within fixed families and does not represent uncertainty over deployment domains.
