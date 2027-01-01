# Custodian comparison: independent v0.4 contract derivation vs sealed targets

Date: 2026-11-22 (America/Mexico_City)

## Frozen evidence

- Stage A ZIP SHA-256: 4daebd2c68477b3256a9e1d5bb87f11e3f278cd82526acf2963dbf11406d8e02
- Stage A manifest SHA-256: 4b8889742bcb3a96092fd4fd4d011c87e2591374362661f738b6a1182f7bbd75
- Sealed task target SHA-256: 41318f902e26f2da6165001ca8243ce81216ecb294da35a7546b9679808e47ac
- Independent source SHA-256: c0cc80fafe4454a0a7af0e884c6ca0ed4a7575da8ca7a98dc1603a3d87b3188b
- Independent results SHA-256: 4930d3f63f98d71675219e5ed06aa6dedccb77dc1c36da55b707da032b00dca2
- Independent report SHA-256: 1b45007d3c837de19dec9a78d947145c945198bac945682248aff6008f6eb398

The v0.4 implementation artifacts were frozen before the custodian reopened Stage B. The reviewing AI read only Stage A and the manifest, not project code or targets. However, the custodian authored v0.4 after discovering v0.3 mismatches against Stage B. Therefore this is independent derivation against a post-comparison public contract, not a blind validation of the original oracle.

## Task comparison

For all 12 tasks, the independent result object equals the sealed expected result, the derived RFC 6901 changed paths map to the target's legacy dotted-path notation, and the canonical final-state hash equals the sealed target hash. This comparison verifies contract/target consistency for the disclosed fixture and input cases. It does not prove that the project simulator implements the contract correctly; the independent code models the specification rather than exercising the project runtime.

## Reset, mutations, isolation, and negative controls

The independent script reports 24/24 modeled app-by-mutation reset cases, six ordered cross-app checks, and five negative controls as passing under its own model. These are not compared to sealed reset targets (none are in Stage B), and no reset implementation or actual app adapter was executed. The cross-app dispatcher and negative controls are model logic, not observed boundary enforcement. The v0.2 AI diagnostic and v0.3 contract discrepancy remain part of the audit trail.

## Gate disposition

The independent contract derivation now agrees with every sealed task target, resolving the v0.3 specification mismatch without changing sealed target bytes. This closes the contract derivation comparison only. It does not close ORACLE-01 or RESET-01: a separate implementation has not been exercised against the actual simulator, no human reviewer has validated semantics, no real adapter boundary was tested, and transient writes overwritten before final state remain outside final-hash detection. Phase 4 remains open.

## Subsequent project-simulator conformance check

After the independent v0.4 artifacts and this comparison were frozen, a separate project-authored runtime replay exercised each task in `task_specs.json` against `PilotEnvironment`. All 12 actual result objects and canonical final-state hashes matched the sealed targets. The checker was run after simulator contract fixes; it is a direct conformance test of the local implementation for these 12 fixture/input cases, not independent ground truth, a blinded comparison, or a deployed application test.

The reset checker was strengthened to apply each exact v0.4 dirty environment independently for each app, verify the full reset fixture/default configuration and event/hash chain, and check six ordered in-memory cross-app rejection probes. The first attempt reused task-mutation operations for reset dirtying and exposed that their functional breaking/nonbreaking semantics differ from the reset contract's observability values. A dedicated `apply_reset_probe_mutation` path now injects the frozen reset values without changing task-mutation behavior. All 24 app-by-mutation reset cells and six cross-app state-preservation checks pass. The cross-app method is synthetic dispatcher logic; it does not establish a production isolation boundary. No human independent review has occurred, so ORACLE-01 and RESET-01 remain partial.
