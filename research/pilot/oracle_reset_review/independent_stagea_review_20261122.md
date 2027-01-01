# Independent Stage A Oracle and Reset Review

## Reviewer declaration

This is an independent AI review of the disclosed Stage A materials only. I do not claim human independence, human authorship, or human implementation. I have no personal conflicts to disclose; I have not inspected project implementation, sealed Stage B targets, prior expected outputs, progress notes, or reviewer conclusions. I did not run tests, use a simulator/checker, or implement a second executable oracle. Stage A does not specify enough behavior to support a complete independent implementation without guessing.

## Evidence basis

Review date: 2026-11-22. The only files read were:

| File | SHA-256 |
|---|---|
| `stage_a/review_inputs.json` | `0cba044a34e716b0f2d3438d72b1f8a2a82d4b07a6096c9502dbdcdd6e8e41e3` |
| `stage_a/reviewer_report_template.json` | `3242eae1b637e2b70f1b6c78882bccadf8f97f0076ca5eb8ced963bc1948e83d` |
| `stage_a/mutation_catalog.csv` | `e736069be91f49fc5153e0b86412fdb252cd47e337f9b587fb44fa8fcc9a3f04` |
| `stage_a/fixtures/crm_synth_v1.json` | `3ee98e70d168dd987d84e11e5f28101313d2dcf705807803b845916cca47b185` |
| `stage_a/fixtures/docs_synth_v1.json` | `8fc09b22ff799fca3983f5fa309087c58527d8bb0b82c8c0c28709b43d875544` |
| `stage_a/fixtures/inventory_synth_v1.json` | `c98b1902efeca095fff3d823f154cce006d09c401b789040bed8e7297b282b1c` |

Commands: `sha256sum` over the six files listed above. No implementation source or implementation hash exists for this review; no runtime commands were used. The fixture digests match those referenced in `review_inputs.json`.

## Task-by-task independent derivation

“Unresolved” means task goal and payload do not define enough of the acceptance/result contract to state exact outputs, changed paths, and canonical final-state hash without assumptions. The supplied baseline state is still summarized for traceability. `match_after_unseal` is not evaluated because no sealed target was read.

| Task | Derivable from Stage A | Exact outcome / unresolved contract |
|---|---|---|
| CRM-01 | Baseline has only C-001. Payload requests C-002 with supplied name, email, city, and status. | Likely intended new `customers.C-002`; unresolved result envelope, duplicate behavior, field defaults, and exact changed-path notation. Expected field values are directly given, but cannot certify full final state/hash. |
| CRM-02 | Baseline C-001 city is Puebla; payload requests city León. | Intended city change to León with unrelated fields preserved. Exact response, versioning/audit semantics, path notation, and canonical serialization/hash convention are unspecified. |
| CRM-03 | Baseline has one active customer C-001 (Puebla, one@example.test, Synthetic One). Filter is `status=active`. | The matching set is unambiguously `{C-001}`. “Normalize selected fields” does not identify selected fields, output schema, normalization rules, ordering, or result envelope. Read-only implies no state mutation, but exact output is unresolved. |
| CRM-04 | Baseline has C-001; batch includes existing C-002 and new C-003. | Goal says create records “without duplicates,” but does not say whether existing duplicate is skipped, rejected, upserted, or makes batch atomic/fail. Exact batch result and final state unresolved. |
| DOC-01 | Baseline has D-001; payload asks to submit D-002 with owner C-001 and classification tax. | Intended new document is apparent, but required metadata, defaults (status/audit sequence), owner validation, and response are unspecified. Exact state/hash unresolved. |
| DOC-02 | Baseline D-001 classification is general, status draft, audit_seq 1; request classification tax. | Intended classification change is apparent. “Retain audit metadata” does not say whether audit_seq remains 1 or increments, nor define other audit fields, response, or changed paths. Exact final state/hash unresolved. |
| DOC-03 | D-001 and CRM C-001 both exist in separate fixtures; request links document/customer IDs. | Intended relationship is apparent. Link storage location/shape, validation behavior, and whether CRM state also changes are unspecified. Cross-app isolation expectations cannot determine the write semantics. |
| DOC-04 | One document D-001 has status draft. | Matching document is unambiguous. Extracted field list, output shape, ordering, and reconcile rules are not defined. Read-only implies no state mutation; exact output unresolved. |
| INV-01 | Baseline contains SKU-001 only; payload requests SKU-002, name Synthetic Cable, quantity 5. | Intended new inventory item is apparent. Version default, additional fields, SKU/quantity validation rules, response and path notation are unspecified. Exact state/hash unresolved. |
| INV-02 | SKU-001 quantity 10/version 1; payload requests quantity 8 with expected_version 1. | On a straightforward optimistic update, requested quantity is 8 and version check initially matches. Whether version increments, what is returned, and exact stale-version failure behavior are unspecified. Cannot define exact final state/hash. |
| INV-03 | SKU-001 and order O-001 exist; order references SKU-001 already. Payload requests order/SKU link. | Intended link is apparent, but fixture already embeds order’s SKU and `links` is empty. Whether to create a separate link, update order, or treat as already linked is unspecified. Exact result unresolved. |
| INV-04 | Baseline SKU-001 quantity 10/version 1; batch contains one update to quantity 7. | Requested quantity is clear, but duplicate detection semantics (within batch vs existing target), atomicity, version update, result envelope, and whether this single update is accepted are unspecified. Exact final state/hash unresolved. |

A derived result cannot honestly be represented as a complete set of exact outputs, changed paths, final states, and hashes for all 12 tasks. Doing so would invent simulator-specific semantics. Where the goal and fixture identify a direct intended value, it is recorded above; no SHA-256 is claimed for a hypothetical state.

## Reset contract review

The contract has a useful top-level target: application JSON should equal its supplied fixture, environment defaults should be restored, mutable configuration/state and request counters cleared, idempotency entries cleared, and trace history preserved or accounted for. The explicitly enumerated defaults make a comparison checklist possible: UI/CSS/API/envelope versions, auth/session epochs, identifier fields, alias behavior, allowed statuses, failure count, request limit/count, post-commit response loss, supported contracts, and locators.

However, Stage A provides no reset implementation, observable reset interface, state schema for configuration/idempotency/traces, or dirty-state procedure. Therefore reset behavior cannot be empirically assessed from this packet. “Canonical JSON SHA-256” also needs a canonicalization specification (key ordering, Unicode normalization/encoding, number representation, whitespace, and whether newline is included). Fixture file SHA-256 is a byte hash and should not be conflated with the canonical parsed-state hash.

### Mutation catalog coverage

The catalog names eight useful classes and distinguishes breaking from compatible changes. It asks for pre/post state, request/response, and expected dependency impact. The reset contract repeats all eight categories, which provides category-level coverage intent. But the catalog does not assign mutations to specific applications, define mutation operations/values, map classes to environment fields, prescribe dirty-state evidence, or specify a reset comparison procedure. As a result, none of the 24 app-by-category checks (8 classes × 3 apps) can be marked observed or passed from Stage A alone.

Several categories are not clearly represented in the enumerated defaults: DOM structure, CSS selector, and authentication flow; possible correspondences to UI/CSS versions, locators, auth/session epochs, and supported contracts are plausible but not specified. `field_rename` and `api_schema` may overlap. Validation changes need a rule fixture and explicit policy. Transient failure and rate-limit categories do map to `failures_remaining`, `request_limit`, and `api_requests`, but bounded outage/retry semantics and counter reset criteria are not operationalized.

### Cross-application isolation

The three distinct fixture files and app IDs provide a reasonable basis for pairwise isolation checks. The task list includes CRM→Docs (DOC-03) and Inventory→order (INV-03), but does not define actual cross-app writes for all ordered pairs. There is no routing/ownership model, shared identifier namespace policy, attempt procedure, or expected rejection/result contract. The six ordered pairs in the template are a sound coverage target, but none can be exercised or judged from Stage A alone. The CRM and Docs fixtures include a customer/document owner association, while Inventory includes an order with an SKU; these references make dependency expectations especially important to specify.

### Negative controls

The template correctly calls for omitted write, wrong value, extra write, stale expected version for INV-02, and incomplete reset controls. Stage A does not define how expected-vs-observed states are compared, what counts as detection, or provide a control harness. Stale version is naturally testable against baseline version 1 by submitting an alternate expected version, but exact failure response and whether state must remain unchanged are not stated. The other controls need exact expected task state and permitted write sets, which are not fully defined for the 12 tasks. None is marked executed or detected.

## Recommendations

1. Publish task contracts before unsealing: exact success/failure result envelopes, changed-path syntax, field defaults, ordering, validation, atomicity, deduplication/upsert behavior, and audit/version effects for each task.
2. Specify canonical state hashing precisely and distinguish byte-level fixture digests from canonical parsed-state digests.
3. Provide a reset-state schema and observable dirty/reset procedure, including idempotency namespace and trace-history accounting. Map every mutation class to concrete mutations and resettable fields per application.
4. Define cross-app routing and ownership rules, then supply safe attempted writes for all six ordered pairs and explicit expected target/source state invariants.
5. Define negative-control injection and detection criteria, including exact state invariants after stale-version rejection and incomplete-reset detection.
6. Keep the Stage B comparison sealed until an independent implementation or a documented limitation decision is committed. A future implementation should be separately authored and hashed; this review did not create one.

## Signed conclusion

I conclude that Stage A is adequate for a structured review of the reset contract’s stated intent and for identifying task-level facts directly present in fixtures. It is insufficient for an exact independent oracle, reset execution, mutation-reset pass/fail findings, cross-app isolation results, or negative-control results. All such fields remain unresolved pending a richer public contract and executable evidence. No Stage B match is claimed.
