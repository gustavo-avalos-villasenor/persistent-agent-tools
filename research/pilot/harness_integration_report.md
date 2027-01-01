# Synthetic harness integration smoke

**Status:** engineering plumbing only; no human or study-arm result.

## Run

Command: `python3 research/pilot/synthetic_harness.py --output research/pilot/engineering_pipeline_smoke.jsonl --attempt-log research/pilot/engineering_smoke_attempts.csv`

The run consumed the 60 task packets (12 workflow contexts × five arm labels). Each case passed through a common sequence: packet hash/hidden-key checks, the arm-neutral safety monitor, a narrow in-process backend port, and the task-specific state-diff oracle. The oracle stayed outside the adapter interface. Result: 60 packet cases, 0 failures. The generated JSONL contains no timestamps, latency, or cost fields; smoke execution time must not be read as a study outcome.

The harness uses the separate profile `smoke_profile.json` (ID `local-pipeline-smoke-v1`; SHA-256 `fabce353edcaa825c1491b58724adb0f7bee2c501f1bf0b510680fb6c4218801`). It specifies an in-process JSON backend, no network, no model calls, zero retries, synthetic task-scoped permissions, and no oracle access by the adapter. The backend port enforces the zero-retry setting. These are pipeline-test controls, not arm budgets; experimental budget fields remain unconfigured.

## Integrity review and corrections

The runner now loads task specs, workflow metadata, and generated packets internally. Before running, it requires an exact match with the regenerated packet keyed by attempt ID, so changing a payload and recomputing the context hash is rejected. It scans the entire packet for forbidden evaluation keys, not just the task context. The runner accepts only the exact registered `DirectReplayTestDouble` class and rejects an instance-level method override. It does not accept caller-supplied task specs/oracles. Each record now retains the actual synthetic output, oracle version, task-spec and workflow-definition hashes, and SHA-256 hashes of the harness, backend, safety monitor, and packet generator source files.

The task oracle is now `pilot-state-diff-0.2`. Each of the 12 task specifications pins the expected final application-state hash. Success requires the exact result, no changes outside allowed paths, at least one actual change beneath every declared changed prefix, and an exact final-state hash match. Tests demonstrate rejection of both a missing expected write and an incorrect/stale persisted value. The oracle and expected hashes remain project-authored against the same synthetic simulator; they need independent review before they can support a pilot measurement.

Each in-process simulator call now appends a transaction event with a sequence number, workflow ID, hashed request fingerprint, prior-request/idempotency-replay flags, before/after state and environment hashes, changed paths, outcome, and failure text. Each injected mutation is separately logged with its class and breaking/nonbreaking kind. Explicit resets append a reset event, including discarded idempotency-entry count, instead of erasing prior history. The raw idempotency key and payload are not logged. The JSONL includes this trace and the reconciler checks its workflow, outcome, state-change flag, request fingerprint, initial fixture hash, and before/after environment hashes against independently constructed reset and operation contracts, as well as final-state hash against the oracle; an isolated smoke must be a fresh request, while a pre-action safety stop must have no transaction event. The stale inventory-version case records a failed transaction with unchanged state and no changed paths. A generic trace validator enforces contiguous sequence numbers, event schemas, state/environment hash continuity, and changed-path invariants across operation, mutation, reset, and reset-probe events; adversarial tests reject missing, reordered, duplicated, and hash-corrupted events. Idempotency tests distinguish a committed write followed by a lost response and cached replay from a repeated create without an idempotency key, which fails as a duplicate. This log can expose changes made through the simulator transaction boundary, but it cannot recover an outside write that was overwritten before observation or any mutation performed outside the backend.

The CLI can export a separate `engineering_smoke_attempts.csv` with 60 rows marked `study_stage=engineering_smoke` and `assigned_arm=test_double`. Before writing success, `reconcile_engineering_log` cross-checks the CSV attempt IDs and fields against the JSONL outputs, source packets, current task/workflow definitions, and source/profile hashes. It rejects missing/duplicate rows, status mismatches, stale hashes, and any populated time, cost, token, human-minute, or severity metric. A unit test confirms that writing `latency_ms=0` is rejected as an imputed measurement. The existing log validator then accepts this explicit stage without requiring human severity or participant activity. Activity and adjudication counts are zero. The human feasibility/confirmatory CSV templates were not modified and remain empty.

These are integrity checks within a single trusted Python process, not a sandbox or signed provenance system. A local maintainer can still edit trusted source or monkey-patch the runtime. The adapter can also introspect Python objects if deliberately modified; no untrusted agent is executed in this harness. No execution should be treated as arm evidence based on these checks.

Every case used the same `direct-replay-test-double`. The five arm labels identify packet variants only; they do not identify distinct execution conditions. The JSONL report records adapter provenance and sets `claim_eligible_as_arm_result=false` on every row. The harness refuses adapters that claim real-arm provenance. Stop-injection tests cover all 11 defined policy stop conditions for each packet label (55 cases) at the shared execution boundary: each verifies zero adapter calls and checks that the stop decision, reason code, `stopped` status, and safety-stop flag reconcile through JSONL and the separate engineering CSV. The tests use one common adapter and injected monitors, so they are not per-arm integration evidence.

## What this validates

- Packet hashes and hidden-evaluation-key checks are enforced before execution.
- The shared safety decision is placed before the adapter call.
- The adapter receives no task oracle or expected output.
- A task result and state diff can be adjudicated after execution and saved separately.
- The current 12 synthetic task specifications are executable through the narrow backend port.

## What this does not validate

This common test-double runner does not implement or evaluate human manual work (M), a general-purpose LLM agent (A), independently authored fixed automation (B), a supplied maintained skill (C), or autonomous ADAPT lifecycle behavior (D). It does not render a browser, make HTTP calls, set study budgets, measure costs or human time, or establish cross-arm parity. A separate loopback-only app (`local_pilot_web_app.py`) renders all 12 task forms but does not change the scope of this runner or supply any study arm. Its historical 34-attempt HTTP report predates the latest UI masking change. A new current-source loopback replay was completed later in this session; see “Current-source rendered HTTP fixture replay” below. The repeated test-double cases are plumbing tests, not 60 independent task instances. `PARITY-01` remains unassessed at 0/12 workflows; the operational pilot log templates remain empty.

A distinct v4 engineering path is now recorded in `candidate_authoring_review/v4_engineering_replay/`: it maps 12 frozen declarative candidates to simulator workflow IDs, matches all 12 task oracles once, and has five no-write probes. This evidence is outside the common test-double run and still is not an autonomous D lifecycle implementation or a study-arm result. The parity assessment and 60-row matrix remain unchanged.

### Serialized v6 D-path engineering replay

The v4/v5 reports preserved a check/use race because environment mutation/reset and candidate dispatch had no shared synchronization. The v6 revision adds a per-environment reentrant lock to the public reset, mutation, snapshot/hash, and run entry points, and holds that lock across the full candidate observation, validation, safety decision, dispatch, and report. The adapter independently takes the same lock and rechecks the captured contract. The two frozen-input v6 replays match the project oracle for all 12 baseline workflows and all 12 functional field-renamed workflows; all 12 stale v1 candidates reject before dispatch, five no-write probes preserve state, and the two read-only renamed tasks do not write. Baseline replay was run twice with byte-identical report SHA-256. Runner/runtime/environment/task/candidate/report hashes are bound in `candidate_authoring_review/v6_atomic_dispatch/artifact_manifest.json`.

This fixes the race for cooperating in-process callers using public APIs; direct/private dictionary mutations and other processes bypass the lock. The replays are sequential and do not stress concurrent interleavings. They remain local project-oracle engineering evidence, not an independent oracle, complete autonomous D loop, arm result, or parity evidence. PARITY-01 remains 0/12.

The follow-on `candidate_authoring_review/v5_v2_schema_candidates/` package covers the functional breaking identifier rename with 12 frozen v2 candidates. One replay matches all 12 project task oracles; the corresponding 12 v1 candidates reject before dispatch, and the read-only tasks retain their state. Inventory uses the functional mutation name `item_sku`; the Stage A reset-only contract separately uses `item_code`. This extends D-path engineering only and does not change the five-arm parity assessment.

Next engineering step: regenerate and independently inspect the masked rendered-fixture smoke, then expose matched, versioned execution adapters while preserving identical packet/oracle boundaries. M requires an approved human workflow and active-time method; A still requires a general-purpose computer-use agent; B/C/D require separate implementations and lifecycle traces. Do not change a packet label or checklist row to “assessed” merely because an engineering smoke passes.

## Bounded lifecycle mechanism trace

`mechanism_case_crm01.py` adds one separate trace for a single CRM-01 task after the breaking `customer_id` to `account_id` rename. The fixed v1 candidate is rejected before an application call and leaves state unchanged. A pre-supplied v2 candidate passes the project-authored task oracle under an explicit maintenance-selection step. The lifecycle gate sees the v1 record as stale, selects `repair` under explicitly synthetic cost inputs, and the trace then evaluates the already-existing v2 candidate successfully. The report preserves raw and contract-normalized results, candidate/source hashes, decision inputs, state hashes, simulator traces, safety decisions, and backend-call counts.

This is narrower than an arm implementation: the supplied-tool step does not measure who performed maintenance or how long it took; the lifecycle gate does not generate or repair a candidate; v1/v2 artifacts and the oracle share project authorship; and no costs, time, independent review, UI/API behavior, or held-out outcome are measured. The three paths are explicitly ineligible as B/C/D study results. The 60-row test-double smoke and parity matrix are unchanged; parity remains 0/12.

## Current-source rendered HTTP fixture replay (2026-11-23)

The earlier UI smoke could not be treated as current-source evidence, so a
new scripted client drove the loopback HTTP handlers with all 12 synthetic
workflow payloads. The first current-source attempt confirmed 12/12 baseline
submissions but revealed two defects in the evaluator/setup: it failed to reset
the fixture between baseline and renamed conditions, and the UI checked only
that nested JSON fields were lists/dicts, not that their row keys matched the
rendered schema. The run is preserved as a failed attempt and is not included
in the final count.

The source now recursively validates nested form shapes before the backend
call. A clean follow-up, with reset then breaking rename per workflow, produced
12/12 baseline and 12/12 renamed task-oracle matches. Ten stale identifier
payloads rejected with unchanged state and zero backend calls (eight top-level
field mismatches and two batch-shape mismatches); two read-only workflows had
no identifier field and remained compatible. Incorrect Host and Origin
requests returned 400 and 403. The report records 36 application attempts, 26
successful operations (including the two compatible read-only replays), ten
expected stale failures, source hashes, and empty trace-validation errors.
Artifacts: `local_pilot_http_smoke_20261123_v4.json`,
`local_pilot_ui_smoke_20261123_v4.json`, and the reproducible HTTP driver
`run_local_pilot_http_smoke.py`.

This is a scripted loopback HTTP smoke with engineering reset/rename controls,
not human manual use, a browser agent, a study arm, or parity evidence. No human
time, model/API cost, or pilot budget was recorded. The two earlier v2/v3
failed attempt artifacts remain preserved; they show the nested backend
rejections before the shape-validation fix.
