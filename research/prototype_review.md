# Internal Engineering Review: Synthetic Phase 4 Prototype

**Reviewed:** 2026-11-22  
**Implementation:** `prototype/adapt_synthetic.py`  
**Recorded run:** `prototype/sample_run.json`  
**Scope:** Local engineering feasibility only.

## What is exercised

The fake application changes its identifier field from `customer_id` to `account_id`. A manually supplied contract is registered, used once, rejected after the schema mutation without a state change, updated and validated against the current schema before activation, used again, and then its earlier registry version is reactivated. Registry persistence is JSON-backed and file replacement is atomic. The reactivated old contract is rejected against the new schema. The audit log records registration, update, and registry-version rollback.

Three automated test groups passed on the final code:

- Strict payload validation, no side effect after schema drift, and rejection of an invalid candidate without changing the active version.
- Persistent registry state, controlled contract update, active-version rollback, safe rejection of the stale contract, and explicit confirmation that rollback did not undo app state.
- Identical recorded outcomes across two fresh runs.

## Additional agent-authored reference artifact (2026-11-22)

To exercise an AI-authored deterministic implementation, `prototype/agent_generated_tools.py` contains separate v1 (`customer_id`) and v2 (`account_id`) create-record tools. Codex authored these from `prototype/agent_generated_task.json` and the observed synthetic schema. The registry stores a versioned implementation identifier; execution checks the registered application contract before dispatch. `prototype/agent_generated_run.json` records the artifact/task SHA-256 hashes and one reproducible run.

The post-authoring synthetic payloads create two v1 records, reject an extra field without a state change, fail closed after a v1-to-v2 schema change, and succeed after registering the v2 artifact. Two additional test cases check these outcomes and run repeatability. The test payloads are separate from the task brief and generated source, but the same project author created them; they are not independent or blinded evaluation.

This is a single Codex-authored reference example, not autonomous tool synthesis: no LLM API, generated-code pipeline, token/cost instrumentation, multi-agent builder, or human comparator is involved. It demonstrates that an AI assistant can author a deterministic task-specific wrapper under a known schema; it does not establish autonomous discovery, synthesis quality, savings, or reliability beyond this toy.

## Reviewer correction

The first worker version changed only a schema version number and called that a controlled update; the fields were unchanged. The independent review changed this to an actual field rename and updated the tests/sample record. The first description also risked implying transactional rollback. The current artifact explicitly limits rollback to the active registry pointer; records already written remain in the fake application. The old tool fails closed after reactivation because it no longer matches the schema.

## Limits

The original lifecycle demo is not an LLM-generated tool: its specification is manually supplied and execution is a hard-coded function. The separate Codex-authored reference tool is an AI-authored code artifact, but it is not produced by an autonomous synthesis pipeline. The fake application is in-memory, has no UI, network, authentication, real API, or concurrent requests; registry persistence does not persist app records. Registry rollback is not transaction rollback. The prototypes do not evaluate the five study arms, human work, economic cost, failure prevalence/severity, repair quality under an independent held-out study, reuse across workflow families, or production behavior. Their tests establish only the stated deterministic code paths in this toy.

**Interpretation:** These checks support that a minimal versioned contract can refuse a known schema mismatch, accept a manually supplied compatible version after validation, and preserve registry history. They do not support claims that AI can discover, synthesize, maintain, or safely operate tools in real environments, nor any cost or effectiveness hypothesis. Phase 4 remains in progress; Phase 5 has not started.


## Constrained AI-authored declarative candidate path (2026-11-22)

`prototype/deterministic_tool_pipeline.py` adds a second, explicitly bounded prototype. Codex authored six JSON candidates from `deterministic_tool_task.json`: CRM single-record/batch tools under `customer_id/status` and `account_id/status`, plus document-submission tools under `document_id` and renamed `file_id` schemas. The candidate format contains no executable source. A fixed interpreter checks exact schema equality, exact input fields, the task identifier, and allowlisted operations with app-specific constrained bindings. The pilot bridge also evaluates two workflow-specific CRM-01 candidates (`tool_pilot_crm01_v1.json` and `tool_pilot_crm01_v2.json`) with explicit identifier, name, email, city, and status inputs. Both match the task result, changed path, final-state hash, and trace; each rejects five malformed, duplicate, or invalid no-write probes and a stale schema. V2 applies the breaking `field_rename` and explicitly maps the logical customer identifier to `account_id`. For DOC-01, both candidates match the output, changed path, final-state hash, and trace; v2 applies the simulator's breaking rename and maps the logical identifier to its declared `file_id` input. The owner is checked against the CRM fixture. All four workflow-specific CRM-01/DOC-01 candidates are promoted into the separate `PilotCandidateRegistry`, which reruns task-level evidence at the promotion boundary and records active candidates per workflow/schema version. The registry binds candidate and evidence digests, stores runtime source hashes, preserves earlier evidence if a source change triggers revalidation, treats identical repeat promotion as idempotent, and rejects candidate-ID reuse with changed content. At runtime it resolves only an exact workflow/schema pair, rejects a mismatched field contract, replays the selected artifact, and stores the selection/replay digest. These candidates are not added to the generic six-candidate registry. All mappings and task oracles are project-authored. Batch execution validates every row and duplicate identifier before writing, then restores the prior snapshot if an unexpected mid-write failure occurs.

Before promotion, `CandidateRegistry.promote` itself reruns 12 positive output/state regression cases (two per candidate), 26 malformed/duplicate/unknown-owner no-write probes, and six stale-schema probes. It records the candidate digest and passing counts; failed candidates are not registered. The fresh deterministic run is recorded in `prototype/deterministic_tool_run.json`. Fifteen focused tests cover output/state regression, cross-app binding, schema drift, payload failures, arbitrary candidate rejection, empty suites, unsupported schema versions, duplicate batches, unknown document owners, mid-write rollback, registry gate enforcement, and repeatability.

This is a useful feasibility refinement: AI authors deterministic declarative tools, while a fixed interpreter owns execution and a local validator owns promotion. It does not execute arbitrary AI-generated code. The bridge adds one synthetic task-level replay, not an independent replication: the project authored the task, candidate, and expected oracle, so common-mode errors remain possible. Regression cases are separate files but not independently generated, access-controlled, or blinded. No model call occurs at runtime, and there are no tokens/costs, competing arms, human review measurements, or real UI/API behavior. Therefore this supports only a constrained AI-design-and-deterministic-execution path; it does not demonstrate autonomous synthesis or comparative effectiveness.

## CRM-02 lifecycle extension (2026-11-22)

The candidate DSL and pilot bridge now include an AI-authored `update_customer` operation for CRM-02, a second workflow family in the same synthetic application. The candidate accepts only the identifier and city fields, uses the exact observed schema, and is interpreted through the fixed allowlist. The bridge exercises baseline and breaking identifier-rename schemas, compares the task output, changed path, and final-state digest to the pinned CRM-02 oracle, and rejects malformed, empty-city, and nonexistent-customer payloads without state change. Its existing pre-action monitor also stops cross-tenant and missing-permission calls before the simulator. Both schema candidates promote and replay successfully in the local registry.

This extends the prototype's workflow coverage from create and submit to update; it does not establish generality across unrelated task families. The two new candidates, probe cases, and expected outputs were produced by the same AI/project author, and the simulator and oracle remain project-authored. The workflow uses an in-process method rather than a real API or rendered UI. There is still no runtime model synthesis, held-out independent evaluation, five-arm implementation, human effort, or economic measurement. Phase 4 remains incomplete.

## Design-input provenance (2026-11-22)

`prototype/build_authoring_packets.py` now emits six schema-versioned design packets for the registered CRM-01, CRM-02, and DOC-01 candidates. Each packet records the supplied task instruction, input payload, schema fields/version observed in the synthetic environment, and a versioned public operation contract containing names, input signatures, bindings, effects, rejection conditions, and result shapes. The operation catalog version/hash is verified against the interpreter. Packets omit oracle outputs, expected final-state hashes, changed-path labels, and mutation-case labels; the bridge checks these forbidden keys, verifies packet/catalog digests, and binds the packet into candidate evidence and the attempt log. This makes the serialized design inputs and their interface contract reproducible and makes their structural separation from scoring data inspectable.

The boundary is limited: the packet builder and candidates are project-authored, schema observations are obtained from an in-process simulator, and the authoring process is not autonomous or blinded. The structural forbidden-key check cannot detect semantic leakage hidden in prose or prove that a human/agent author did not inspect oracle sources elsewhere. The packet is provenance evidence, not evidence of discovery efficacy or independent held-out evaluation.

An internal read-only peer review identified that the original packet omitted the interpreter's operation signatures and that the earlier field name overstated the leakage check. The packet now includes a versioned operation catalog and full candidate-format contract checked against the interpreter, and the report names the check as structural forbidden-key validation. This correction improves completeness and wording; it is not external or independent validation of the research claims.

Four separate Codex subagent contexts received only frozen packets for CRM-02 v2, DOC-01 v2, and DOC-02 v1/v2 and returned candidates without invoking tools. Each canonical hash matched the existing registered artifact and each post-authoring synthetic evaluator passed. Both DOC-02 candidates also passed four malformed/unknown-document no-write probes and two pre-action safety-stop probes. These examples suggest the packets contain enough serialized information to reproduce these four candidates. They are constrained context replays, not OS-isolated authoring, external model calls, independent oracle review, or evidence of general candidate-generation quality; model versions and authoring tokens were unavailable.


## DOC-02 document-classification update (2026-11-22)

The pilot bridge now includes `update_document` for changing the classification of an existing synthetic document. Baseline and renamed-schema candidates both pass the task-pinned output/state/trace oracle, four malformed or unknown-document no-write probes, stale-schema rejection, and pre-action tenant/permission checks. The candidate registry and reconciled engineering log now cover eight workflow/schema pairs across CRM-01, CRM-02, DOC-01, and DOC-02. This is still a project-authored synthetic extension: the candidate, simulator, probes, and oracle are not independent, and no experimental arm or real application is exercised. Phase 4 remains open.


## DOC-02 packet-only reproduction (2026-11-22)

Two fresh constrained Codex contexts received the frozen DOC-02 v1 and v2 design packets separately. Both returned candidates with canonical SHA-256 identical to the registered artifacts. Scored after authoring, each passed the project-authored task evaluator, four malformed/unknown-document no-write probes, and cross-tenant/missing-permission stops. These are packet-reproduction examples, not independent oracle checks: tools were not used, but the interactions were not OS-isolated and model/token-cost metadata was unavailable.

## Oracle and reset review handoff preparation (2026-11-22)

Prepared `research/pilot/oracle_reset_review/` as a two-stage reviewer handoff. Stage A includes 12 task goals and payloads, the three baseline fixtures, a frozen reset contract, and a report template. Expected outputs, changed paths, and final-state hashes are held separately under `sealed_stage_b/` so the reviewer can freeze independent derivations before comparison. `manifest.json` binds all six Stage A files (12 goal/payload records, three fixtures, reset contract, eight-category mutation catalog, and reviewer template) and the sealed target file by SHA-256. This only makes an independent review reproducible and ready to commission; no external reviewer has completed it, so oracle/reset independence remains an open Phase 4 gate.


## DOC-02 renamed-schema packet reproduction (2026-11-22)

A separate constrained Codex context received the DOC-02 v2 packet for the breaking `document_id` to `file_id` schema. Its candidate hash matched the registered v2 artifact and it passed the synthetic evaluator, four no-write probes, safety stops, and trace checks. Together with the v1 run, this covers packet reproduction for both DOC-02 schema versions, but still does not establish independent authoring or oracle validity.

## CRM-01 lifecycle mechanism trace (2026-11-22)

`research/pilot/mechanism_case_crm01.py` runs three separately labeled engineering paths for CRM-01 after a breaking `customer_id` to `account_id` rename. The fixed v1 candidate fails schema validation before the application call and leaves state unchanged. A supplied v2 candidate passes the project task oracle after an explicit maintenance-selection step. The lifecycle gate routes a stale v1 record to `repair` under synthetic cost inputs; the trace then evaluates the already-existing v2 candidate and passes the oracle. It records candidate and source hashes, policy decision, state hashes, normalized output, simulator trace, and backend call count.

This is not experimental arm execution. The v2 artifact is not generated or repaired by the gate, the maintenance work has no person or time measurement, all candidate/oracle authorship is project-local, and the comparator is one workflow and one mutation. No parity, independent validity, economic, or causal claim follows. See `pilot/mechanism_trace_crm01.json` and `pilot/harness_integration_report.md`.

## Rendered CRM-01 interface fixture (2026-11-22)

`research/pilot/local_crm_web_app.py` serves a single English CRM-01 form over loopback, backed by `PilotEnvironment` in memory. The page presents the synthetic task/input, current app state, and a blank form whose identifier field changes from `customer_id` to `account_id` after the engineering mutation. It invokes the shared safety monitor before the UI operation, requires the exact same-origin header for every POST, enforces a loopback Host, bounds and validates form input, and records every parsed task submission (including malformed/stale-field failures) with pre/post state and environment hashes, trace events, safety decision, source hashes, and backend-call count. `local_crm_ui_smoke.json` records two rejected-before-backend submissions and two successful baseline/renamed-schema submissions. Both successful states match the CRM-01 expected state hash; the complete reset/mutation/operation trace validates.

Firefox headless rendered the baseline form. HTTP inspection confirmed the renamed form field and successful submission; same-origin POSTs worked, while foreign-origin and missing-origin requests were rejected. A second Firefox screenshot attempt for the renamed page timed out after a compositor error, so the renamed visual inspection is unverified; its rendered HTML and behavior were checked over HTTP. This single-workflow fixture has been superseded for task coverage by `local_pilot_web_app.py`, which renders all 12 synthetic task forms and hides oracle outcomes and fixture mutation controls in normal task mode. Its earlier 34-attempt HTTP smoke recorded 24 successful baseline/renamed submissions and 10 stale-field failures, but the report hash predates the masking change and current socket restrictions prevented repeating the run. Neither fixture supplies a participant, measured human time, general computer-use agent, independent review, parity, or cost evidence. They are not an approved pilot or production security boundary.

## Twelve-workflow rendered task fixture (2026-11-22)

`research/pilot/local_pilot_web_app.py` renders one form per task specification across CRM, documents, and inventory. The regular task view does not expose oracle verdicts or fixture reset/rename controls. Those controls are only included when launched with `--engineering-controls`, an explicit engineering-only mode. Its execution path continues to run the shared safety monitor and project-authored task oracle and records all attempts and source/state/trace hashes internally.

The previous engineering HTTP run covered 12 baseline forms, 12 renamed-schema forms, eight top-level stale-identifier rejections, and two nested stale-identifier rejections: 24 exact local oracle passes and 10 failures with unchanged state. Eight failures were rejected before backend calls; the nested cases reached simulator contract rejection. All workflow traces passed validation. However, this JSON report's source hash refers to the pre-masking server source. The current environment refused the loopback bind, so this iteration did not repeat the HTTP smoke against the changed UI. Treat the counts as historical engineering evidence pending a new report, not as verification of the current server revision. The page set is still synthetic and project-authored; no task was performed by a person or general-purpose computer-use agent. It does not instantiate M/A/B/C/D, demonstrate parity, or close Phase 4.
