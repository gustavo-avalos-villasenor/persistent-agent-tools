# Exploratory agent pilot: Codex, D vs A, Odoo 17 -> 18

Miniature Study 1 (paper Section 8.3). One replicate; not confirmatory.

- Agent: Codex CLI 0.171.0, `codex exec`, model `gpt-6-luna`, reasoning effort low
  (installation defaults), sandbox `workspace-write` with network access (local ERP only).
- A (cold): each request is a fresh Codex session in an empty directory.
- D (tool-building): first request = Codex build session leaving `tool.py` + `contract.json`;
  later requests = harness contract check + direct tool run (no LLM); blocked/erroring tool
  -> Codex repair session.
- 4 operations x 3 requests on Odoo 17, then 3 on Odoo 18, per arm. Version-aware oracles.
- Workdirs (agent-built tools) are in `/home/Papers/Determ/pilot-ws/` (outside the project tree);
  snapshots of every built/repaired tool are in `run*/logs/*_artifacts/`.

## Runs
- `smoke_run/`: 1-op smoke test of the harness.
- `run1/`: all four ops. **The maintenance operation of run1 is invalid**: the task was
  ambiguous (duplicate equipment names in Odoo demo data) and the oracle compared against
  the display name (which appends the serial number). Kept for transparency, excluded.
- `run1b/`: maintenance operation rerun after the fix (six synthetic plant assets with
  unique names created idempotently by the harness).
- `run1_final/`: run1 (other three ops) + run1b; `summary.txt`, `cumulative_series.json`.

## Reproduce
```
python3 -I harness.py OUT_DIR WORK_ROOT --requests 3 [--ops op1,op2]
python3 -I combine.py      # builds run1_final from run1 + run1b
python3 -I analyze.py RUN  # per-arm/op tables
```

## Result (run1_final)
Both arms 21/24 correct. D: 349 s vs A: 845 s; 6 vs 24 LLM sessions; 13.6k vs 30.5k
output tokens. C2 ops: D's contract check blocked the stale tool, Codex repaired it
(28-58 s). C5 op: D's tool passed the check and returned 40 instead of 4 on all three
post-upgrade requests; A returned 47, 47, 4. No human review time measured.
Audit: no agent command referenced project paths outside its working directory.

## Replicate 2 (`run2/`): gpt-5.6-luna, effort low
`python3 -I harness.py run2 WORK --requests 3 --model gpt-5.6-luna --effort low`
(switched to this model to save quota). Both arms 21/24. D: 284 s vs A: 1148 s;
6 vs 24 LLM sessions; 11.4k vs 49.9k output tokens. C2: blocked + repaired (43-57 s).
C5: both arms silently returned 53 instead of 4 on all three post-upgrade requests.
Audit: no out-of-workdir access. From now on the default for new runs is
`--model gpt-5.6-luna --effort low`.

## Replicate 3 (`run3/`): A vs D+ (contract + canary acceptance check), 6 ops incl. 2 C5 paraphrases
`python3 -I harness.py run3 WORK --requests 3 --behavioral --model gpt-5.6-luna --effort low --ops ...`
Canary instance: `canary.py` (template DB `canary_tpl` per version, re-created as `canary` before
every check; expectations: stock on hand = 15, non-stocked goods = 3).

## Harness v2 (`harness2.py`) — fairness fixes after the critical review
- D gets the natural-language request like A; an LLM router (Codex, read-only sandbox) maps it
  to tool params using the agent-defined `signature.json`. Router time/tokens are counted.
- The agent defines the tool's parameters at build time (no harness-defined signature).
- Arm `Am`: cold agent with a persistent `notes.md` per operation (no reusable code).
- `--versions 18,19` for the held-out transition.

## Held-out transition 18 -> 19 (`heldout/`)
`heldout/canary_freeze.txt`: sha256 of canary.py recorded before Odoo 19 was pulled.
`heldout/heldout_18_19_tools.json`: tools built in runs 1-2 run on 19 without an LLM:
6 working tools keep working (contract pass, canary pass: no false alarms); the 2 stale C5
tools stay wrong in production and are flagged by the canary.

## Human review timing
Run yourself: `python3 -I review_cli.py run2 run3 --reviewer <name> --role operator`
(timed approve/reject of every built or repaired tool; appends to human_review.csv).

## Statistics
`python3 -I stats.py run1_final run2 run3 ...` -> Wilson 95% CIs for success, paired-bootstrap
95% CIs for time and output-token ratios vs A.

## Reproducibility
Images are pinned by digest in `../docker-compose.yml` (`../image_digests.txt`).

## Canary sensitivity by mutation analysis (`heldout/mutation_canary.py`)
70 single-point mutants (drop filter clause, flip comparison operator, negate boolean,
shift numeric constant) of the six D+ tools from run3, run on the Odoo 19 canary and on
production data. 42 mutants are wrong on production data (6 of them only visible on Odoo 18
data, where the C5 truth is non-zero); the canary rejects 41 (98%), no false alarms.
The escape (equipment lookup without name filter) is caught after adding two distractor
assets to the 19 canary (`mutation_canary_maint_distractor_v19.json`).
Design rule: every lookup a tool performs on the canary must be ambiguous without its filter.

## Replicate 5 (`run5/`): harness v2 (routing, agent-defined signatures) + D+ on 17 -> 18
A vs D+, 5 ops (incl. C5 phrasing 2), 3 requests per version.

## Study 2 materials: `../study2/` (stimuli from real runs, questionnaire, prereg, power).

## Arm B: conventional fixed automation (`baseline_b.py` -> `runB/`)
Hand-written scripts for the 4 ops (Odoo 17 contract), same request stream, same oracles,
no LLM, no repair. 17: 12/12 correct (0.01-0.7 s). 18: maintenance ok; product creation loud;
stock report and C5 count silent on every request. Total 15/24, 6 silent, 3 loud.

## Blind canary test on Odoo 15 -> 16: see `../blind15/README.md` (8/8 agreement, 0 false alarms).

## Replicates 6-7 (`run6/`, `run7/`): A, Am, S (skill library), D+ with routing, Odoo 17 -> 18
`python3 -I harness2.py runN WORK --requests 3 --behavioral --arms A,Am,S,D --versions 17,18 --ops <4 ops>`
Per arm over both (48 requests): A 43, Am 40, S 39, D+ 47 correct; silent 5 / 8 / 9 / 1;
time vs A 1 / 1.24 / 0.58 / 0.45 (`arms_stats.py`). S reran its stale stock script after the
upgrade (0 stock); Am and S missed every C5 request; D+ answered C5 6/6. D+'s one silent
failure: an agent-defined parameter held a schema value and the router filled it with the stale
value after the repair ("leaky signature").
Pooled 1-7 (`pooled_stats.py`): A 151/178, D/D+ 170/178; time ratio 0.45 [0.35, 0.58].
