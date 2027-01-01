# Multiflow v6 serialized-admission replay

This frozen engineering revision shares one per-environment reentrant lock across public reset/mutation/run operations and the complete local attempt. It resolves the previously documented cooperating-caller check/use window. See `runtime/README.md` for the concurrency contract and limits.

## Evidence

- `engineering_replay.json`: all 12 baseline task results, changed paths, and state hashes match the project-authored local oracle; all five CRM-01 malformed/permission/tenant/stop/stale-schema probes preserve state and make zero simulator calls.
- `field_rename_replay.json`: all 12 v2-schema task results match the project oracle after the functional identifier rename; all 12 baseline v1 candidates reject before dispatch; both read-only tasks preserve state. The candidate set and manifest are the previously frozen v5 v2 artifacts.
- Both replay scripts verify SHA-256 for candidate manifests, task specs, runtime, and `prototype/pilot_environment.py` before execution. `artifact_manifest.json` additionally records the byte hashes of candidates, scripts, and outputs.
- `run_concurrency_replay.py` pins its inputs and exercises 20 event-coordinated thread interleavings in each ordering: a public field-rename mutation attempts to enter while a validated CRM-01 attempt is held at pre-dispatch, and a breaking rename is completed before a stale CRM-01 attempt. All 40 cases passed; see `concurrency_replay.json`.
- The concurrency report SHA-256 is `44769d3a79b1b751eae07ac859edc6739ec6afcc38478e30cc06c19026174c4e`; the current artifact manifest SHA-256 is `07de020f494f8e39d151bb130a3d16186fc3eb88b565b72bb0a40314e658a091`.

The baseline replay was run twice and produced identical report SHA-256 `607b8ff5cb9c0c4d879196c27d6240c7f06255b491f42b8615f43d7b5bbc273b`. The schema-drift report SHA-256 is `714ef113fb76b501975f5fc80acebdc65c81e2cf990cbc4ba4c475f81e361cbb`.

## Boundaries

The lock is an in-process cooperative boundary. Direct writes to public dictionaries, private mutation helpers, or other processes can bypass it. The threaded replay covers only the two named CRM-01/public-API orderings with synthetic fixtures; it does not cover every possible schedule, simultaneous reset, separate processes, external adapters, or transient writes overwritten before final-state checks. This does not create an autonomous LLM synthesis/reuse/repair loop, a complete D study arm, independent ground truth, comparator parity, or participant evidence. PARITY-01 remains 0/12.
