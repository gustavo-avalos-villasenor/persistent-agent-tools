# D-candidate runtime compatibility review

## V9.2 registered lifecycle replay (2026-11-23)

The v9.2 runner verified frozen v8 inputs and connected their candidate sets to
a new atomic, persistent registry keyed by exact workflow and observed schema.
All 12 v1 candidates passed local result/state/trace/safety checks and were
admitted; registry resolution selected the exact candidate digest for all 12
baseline replays. After the functional breaking rename, all 12 workflows had
no v2 registry match and each stale v1 artifact was rejected before dispatch
with unchanged state and no additional trace event. The frozen v8 repair set
then passed 12/12 validation attempts, was admitted alongside v1 history, and
passed 12/12 registry replays. The registry retained 24 candidate versions,
24 exact workflow/schema contract keys, and 24 promotion audit events. The
report is `candidate_authoring_review/v9_registered_lifecycle/run_v9_2/lifecycle_report.json`
(SHA-256 `e7dddde3f66916233aa0e171a24a7ff8dbe056f648df7ffb3d180c10f11003ca`);
the registry SHA-256 is `c5a69fd24c9d0ac01a725c138e8dc7522236201b61c06da3af71fe45d6860600`.
The read-only registry integrity audit found no candidate/evidence digest,
active-pointer, safety, trace, or summary-count inconsistencies; its report
is `candidate_authoring_review/v9_registered_lifecycle/registry_qa_report.json`.

This shows the fixed v4/v5 catalog artifacts can be admitted, selected,
reused, and versioned in one project-authored local runtime. It does not
establish an LLM call, autonomous discovery, general repair, independent
oracle correctness, live-record continuity, human/resource cost, D-arm
eligibility, or parity. All interrupted pre-v9.2 attempts are retained under
the v9 directory and are not counted as candidate results. Phase 4 remains
open.

## v6 concurrency-hardening continuation (2026-11-23)

The v4 replay disclosures identified a check/use race between mutable environment validation and dispatch. Rather than rewrite the frozen v4/v5 reports, the project now preserves a separate `candidate_authoring_review/v6_atomic_dispatch/` revision. `PilotEnvironment` uses a shared in-process RLock for public reset/mutation/snapshot/hash/run entry points. The v6 attempt holds the lock across observation, candidate/payload validation, safety decision, simulator dispatch, and report assembly; the adapter also performs a locked contract recheck.

The frozen baseline replay again matches 12/12 local task oracles and 5/5 no-write probes. A second v6 replay using frozen v2 rename candidates matches 12/12 renamed task oracles, rejects 12/12 stale v1 candidates before dispatch, and preserves both read-only task states. The baseline replay report is byte-identical across two invocations. Report hashes: baseline `607b8ff5cb9c0c4d879196c27d6240c7f06255b491f42b8615f43d7b5bbc273b`; rename `714ef113fb76b501975f5fc80acebdc65c81e2cf990cbc4ba4c475f81e361cbb`. Artifact manifest SHA-256: `b1cec6a11c0a59bcf4b4c7b9a538a028f038db855e1bb5cddc20d5c04e62308b`.

This closes the documented race only for cooperative public API calls in one process. The replay remains sequential, so no interleaving stress has been performed; direct/private writes and another process bypass the lock. It is still local project-oracle engineering, not independent truth, a complete autonomous D loop, arm execution, or parity. Phase 4 remains open and PARITY-01 remains 0/12.

**Date:** 2026-11-23  
**Status:** candidate authoring package is not executable by the current registered-candidate runtime. No arm-level result is claimed.

## Scope and evidence

Reviewed the 12 JSON artifacts under `/tmp/d_candidates` against the public contract in `research/pilot/oracle_reset_review/stage_a/task_contracts.md` and the existing declarative interpreter in `prototype/deterministic_tool_pipeline.py`. The candidate authoring agent was instructed not to inspect sealed expected outputs or task-oracle files. This review is a structural comparison only; it did not execute candidate operations.

The package contains all 12 workflow IDs, but only four operation names overlap with the interpreter allowlist (`create_customer`, `update_customer`, `submit_document`, and `update_document`). None of the 12 `app_schema` objects has the runtime's required `fields` array; they instead contain `identifier_field`. Candidate operation bindings use `{{field}}` placeholders and operation-specific keys, while the interpreter requires exact canonical bindings such as `identifier`, `owner`, and `classification`. All artifacts also use task ID `MULTIAPP-DETERMINISTIC-TOOL-DSL-v3`, whereas the registered-candidate interpreter validates against its own task ID. Consequently, these artifacts cannot be passed directly to `validate_candidate`/`execute_candidate`.

| Workflow group | Artifacts | Structural/runtime finding |
|---|---:|---|
| CRM-01/02 | 2 | Operation names exist, but schema, task ID, and bindings are incompatible |
| CRM-03/04 | 2 | Incompatible structure; `select_customers` and `create_customer_batch` are not allowed operations |
| DOC-01/02 | 2 | Operation names exist, but schema, task ID, and bindings are incompatible |
| DOC-03/04 | 2 | Incompatible structure; `link_document_customer` and `select_documents` are not allowed operations |
| INV-01–04 | 4 | Incompatible structure; inventory application and all four operations are absent from the interpreter |

The reviewed v1 artifacts are now preserved under `research/pilot/candidate_authoring_review/v1_incompatible/`; the ZIP digest is `a2ce60320a80869cc2d7e7d775e63cd2a725dd7340b3bfae2c5491dd0dbe02c0`. The follow-up v2 package is preserved under `research/pilot/candidate_authoring_review/v2_partial/`. V2 emits only four allowlist-shaped candidates (CRM-01, CRM-02, DOC-01, DOC-02) and explicitly marks eight workflows unsupported or not semantically equivalent under the existing catalog. It also flags that structural catalog membership does not establish an executable implementation. Its ZIP digest is `5aac3d56b0d737e227bbf8ae1e7ee741ac42d11c0a4230411c0b540f5dcb420f`; its report digest is `a4e4e2babd4dee777a91539853f1a019587b234c9f1ebfa27d86c7ae3a17509a`.

The v3 draft defined a 12-operation fixed catalog over `PilotEnvironment`, used the project `SafetyMonitor`, and authored 12 baseline candidates. Static review found a time-of-check/time-of-use gap; v3 and its candidate files are preserved under `research/pilot/candidate_authoring_review/v3_pending_integration/` and were not executed.

V4 freezes environment/state snapshots before candidate validation, passes the captured contract through dispatch, checks it again immediately before `PilotEnvironment.run`, and adds an engineering-only report wrapper. Its code and README are preserved under `research/pilot/candidate_authoring_review/v4_engineering_replay/runtime/` (code SHA-256 `7281cb8f3a03487f618e9ec3de29676cfc009fc5da904551370ad0d80f862d6c`). Custodian-side static validation confirmed manifest hashes and accepted all 12 baseline candidates against observed app schemas, mapping each to its expected workflow ID (`static_schema_validation.json`, SHA-256 `8e85662929abfade59e93cdf1b3de91032074bd2258a27029b3ddb1736963607`).

The portable, hash-pinned replay script `run_engineering_replay.py` (SHA-256 `f830108926467374ca943bc8142718491f79beabdc1686fd8494dcb2eb50205a`) was run from the preserved package. It verified the frozen v4 runtime, candidate manifest and task-specification hashes before execution; all 12 task comparisons matched exact result objects, required changed paths and final-state hashes. Five negative probes on CRM-01 (malformed input, missing permission, cross-tenant, injected stop, stale schema) each preserved application state and made zero `PilotEnvironment.run` calls. The resulting report SHA-256 is `3edf743bce0396366a865573bb0383b82f75174d1670d3f5845ed7c2757ae0b2`; the artifact manifest SHA-256 is `008adc7375bcbd765592579c24b240d892aea5f8eb8022c7f695de39aa16be95`. This is local project-oracle conformance for one predetermined candidate set, not independent oracle validation or arm evidence. V4 documents the residual lack of a shared lock around mutation and dispatch; it cannot promise thread-safe atomicity. The code remains an engineering-only path and does not supply autonomous generation, reuse, repair, or five-arm parity.

## V2 schema-drift candidates

A second frozen set under `research/pilot/candidate_authoring_review/v5_v2_schema_candidates/` contains 12 candidates for the functional breaking `field_rename` path. Custodian-side static validation accepted all 12 against fresh mutated app schemas and rejected all 12 v1 candidates as stale, with no workflow calls and no oracle access. The candidate manifest SHA-256 is `7f2991baefb2caeee44cbae0cf110ea3f3fa479d1a2161a296969f700d82b088`; the static report SHA-256 is `61ecea0da8f9bb58592b3a991101691df07624a071b881579deacfe0e5d92cd8`.

After candidate hashes were frozen, a portable replay verified the v1/v2 manifests, runtime, and task-spec hashes; checked operation channels against the task specification; and executed each v2 candidate on a fresh fixture after the functional breaking rename. All 12 matched exact transformed result objects, unchanged canonical state paths, and task-pinned final-state hashes. All 12 corresponding v1 candidates were rejected before dispatch with no writes; the two read-only v2 workflows preserved state. Replay SHA-256 `7214a4665023c11c3acbaaa02652c2a2c0486f3fcf5fe02da763003b0ea21087`; artifact manifest SHA-256 `f0e5c3f4b636c3438519effaed9491d7f57be9f55aa4a27504c49b3a6ede7034`.

The inventory mutation has a scoped naming difference: the Stage A reset-only dirty-state contract says `item_code`, while `PilotEnvironment.mutate("field_rename", ...)` uses `item_sku`. The v2 candidates match the functional mutation only. This does not revise or replace the reset-only package. Exact task/oracle execution of the v2 set remains pending.

## Critical assessment

The files are plausible operation sketches derived from the Stage A public task contracts, but their JSON shape is not the registered-candidate DSL contract already implemented in this project. The names and mappings are not sufficient to make the current interpreter dispatch the task. Adapting the interpreter to accept arbitrary `{{...}}` bindings would weaken the exact allowlist boundary and would still leave six workflows without fixed runtime semantics. Adding those semantics is a runtime implementation task, not a candidate-only correction.

The current evidence therefore does **not** advance D from partial engineering components to 12/12 executable workflows. It exposes two related gaps: the Stage A task contract defines task behavior but does not itself publish the candidate DSL schema, exact runtime operation names, or their canonical binding grammar; and the current DSL catalog/runtime does not represent eight of the twelve task contracts. A future authoring package must receive a frozen public DSL contract, and the project must implement and independently review the missing semantics before asking for 12 candidates. Any extension must retain strict operation and field allowlists, whole-payload validation, atomic batch writes, and no-write rejection behavior.

## Required follow-up

1. Reconcile the public candidate DSL contract with the 12 task contracts without disclosing expected results or final-state hashes.
2. Implement and review the missing deterministic runtime operations and app adapters if the intended scope remains all 12 workflows.
3. Ask an author working only from the frozen public DSL and Stage A task contracts to regenerate the candidate artifacts.
4. Validate each artifact against the interpreter, then execute each task against the resettable simulator and sealed task oracle. Record negative/no-write probes and traces separately.
5. Keep the result classified as a D-path engineering feasibility check. It cannot close five-arm parity, independent B/C implementations, human M runs, or participant/ethics gates.

