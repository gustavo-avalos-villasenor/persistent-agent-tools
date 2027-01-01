# V7 custodian evaluation

This directory is deliberately separate from `v7_ai_authoring_handoff/` and
must not be given to the candidate author. It records the post-freeze
evaluation protocol and runner for a custodian.

## Order of operations

1. Receive all 24 candidate JSON files and `AUTHOR_REPORT.json` in the author
   handoff's `candidates/` directory.
2. Run the author-side `freeze_authored_candidates.py`. Preserve the candidate
   files, author report, and generated `authorship_manifest.json` unchanged.
3. Review `custodian_protocol.json` and `custodian_manifest.json`; they were
   frozen before candidate outputs. The evaluator exits if the protocol,
   author package, evaluator, runtime, simulator, or task-spec hashes differ.
4. Run from the project root:

   ```bash
   python3 research/pilot/candidate_authoring_review/v7_custodian/evaluate_frozen_candidates.py
   ```

The evaluator verifies every frozen candidate and its author report before it
loads `task_specs.json` or uses the project oracle. It first checks all
candidate schemas and payloads without dispatch, then executes 12 candidates on
baseline fixtures and 12 on the functional renamed-field fixtures. It also
checks that each baseline candidate rejects before dispatch under the renamed
contract. The report preserves individual outcomes, diffs, traces, and
failures; the evaluator never edits authored candidates.

This is custodian execution against project-authored synthetic fixtures and
oracles. It is not independent oracle validation, runtime synthesis, a D study
arm, comparator parity, participant evidence, or a causal result. A failure
must be reported as a failure; do not modify candidates after target access.

No author outputs currently exist, so the evaluator has not been run.
