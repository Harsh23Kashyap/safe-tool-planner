# Safe Tool Planner

A finite planning study and interactive workflow bench inspired by [Uncertainty-Guided Likelihood Tree Search](https://arxiv.org/abs/2407.03951). Inspect a saved six-step plan, compare search methods, edit a personal sequence and export a packet checked against the same frozen policy.

**Live site:** [harsh23kashyap.github.io/safe-tool-planner](https://harsh23kashyap.github.io/safe-tool-planner/)

The workflow and categorical probabilities are authored. This is a diagnostic of computational search with known constraints. It does not establish real-model improvement, learned unknown policies or deployed agent safety.

## Findings

The original 256-case study missed its primary certified-completion target: every method certified zero plans at twelve prefix evaluations. Its width-four beam reached no terminal plan at that budget. Both facts are retained.

A separately registered stronger-control follow-up used 256 new case identities. Conditioned search found feasible completions on 188/192 solvable cases; width-two beam found 124, while a goal-distance heuristic found all 192. Conditioned search certified none as optimal; optimistic best-first certified two. The proposal improves discovery relative to width-two beam but loses four completions to the goal-directed control. Its likelihood tradeoff is descriptive, with conditional-regret limits explained in [FINDINGS.md](FINDINGS.md).

The project preserves 128 training cases, 512 test cases, 3,840 method records, exact finite optima, traces, first-output seals, independent checks and fresh replay receipts. [The original protocol](PROTOCOL.md) and [the follow-up protocol](experiments/budget-controls-v2/PROTOCOL.md) distinguish what was frozen before scoring from what followed an inspected result.

## Run and check

Python 3.12 was used locally. The main finite study needs only NumPy; no model weights, APIs or GPU are required.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r inputs/requirements.lock.txt
.venv/bin/python -m unittest test_workflow test_planner -v
.venv/bin/python validate.py
.venv/bin/python experiments/budget-controls-v2/check_and_analyze.py
.venv/bin/python reproduce.py
.venv/bin/python experiments/budget-controls-v2/reproduce.py
```

Fresh reproduction uses temporary output directories and does not overwrite the first collection. Deterministic records are compared exactly on the local environment, excluding timing. Independent numerical reconstruction uses explicit tolerance and does not claim cross-platform bitwise timing or floating-point identity. The checker reconstructs probabilities, feasibility, optima, evaluations and frontier bounds; it does not independently reimplement acquisition or fit the training priors.

## Use the application

```sh
.venv/bin/python website/build.py
.venv/bin/python website/check_projection.py
.venv/bin/python website/check_release.py
python3 -m http.server 8000 --bind 127.0.0.1 --directory dist
```

Open `http://127.0.0.1:8000/`. The default overview discloses the original failure and stronger-control tradeoff. Open the bench to explore both cohorts. A case query links directly to a saved workflow.

Personal edits remain in browser storage, with session-only recovery when storage is unavailable. An export is a personal review packet, never a new research result. To check a downloaded packet:

```sh
.venv/bin/python planner.py check your-plan.json
```

Or create one locally:

```sh
.venv/bin/python planner.py create control-holdout-0-01 inspect transform export wait wait wait --output my-plan.json
.venv/bin/python planner.py check my-plan.json
```

The checker binds the known case and protocol digest and rejects extra fields, stale references, unknown actions and oversized plans. It reports whether a sequence is legal and complete. It executes zero external actions and never infers an optimality certificate from legality alone.

## Source and quality scope

See [SOURCE_READING.md](SOURCE_READING.md) for the paper version, selected source revision and adapter-diagnostic outcomes. The global-frontier search is a new adaptation, with substantial exact-oracle supervision from independent training cases. It is not the unchanged authors' recursive ULTS implementation.

Browser JSON projections are checked against every saved record. Private native QA fixtures, screenshots and owner outreach are excluded from deployment and the repository. Automated accessibility results are separate from manual spoken-reader, operating-system motion, complete contrast/formatting and human-usability checks. Local checks are not proof of hosted delivery; publication evidence is recorded separately after deployment.
