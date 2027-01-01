# V9 registered candidate lifecycle replay

V9 connects frozen v8 author outputs to an atomic, persistent workflow/schema
registry and the v6 deterministic runtime. It imports the v8 baseline set,
validates each candidate against the local synthetic task oracle, registers
only passing artifacts, and replays each selected entry by exact observed
schema. It then applies the functional schema rename, verifies that each
registered v1 candidate fails before dispatch, imports the already-frozen v8
repair output, validates and registers it as a new schema version, and replays
the v2 entry. Prior versions remain in the registry and failures are retained.

This is a custodian-run engineering replay. V8 Stage 2 authoring occurred
after a schema change was shown to the author, but the authoring itself is an
external step; this coordinator does not call an LLM. Task specs, simulator,
runtime, and oracle are project-authored. No human labor, model-token cost,
independent validity, study-arm status, or parity is established.

The evaluation sequence and byte inputs are frozen in
`custodian_protocol.json` and `custodian_manifest.json` before running
`run_registered_lifecycle.py`. Run from the repository root:

```sh
python3 research/pilot/candidate_authoring_review/v9_registered_lifecycle/run_registered_lifecycle.py
```

Outputs for the corrected v9.1 replay are written under `run_v9_1/`. A runner
refuses to overwrite an existing registry or report. Failed preflight and
aborted-run records are preserved in `attempt_history.md`.
