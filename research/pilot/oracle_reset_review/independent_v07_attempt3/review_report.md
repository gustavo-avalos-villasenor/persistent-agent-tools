# Stage A v0.7 independent implementation — attempt 3

**Review date:** 2026-11-22  
**Scope:** v0.7 Stage A package only; no project implementation or sealed targets were read by the reviewer. Attempt 3 supersedes the incomplete reset/cross-app/negative-control claims in attempt 1 and the incomplete mutation trace in attempt 2.  
**Review type:** AI-authored independent contract implementation. It is not human review or deployed-system validation.

## Frozen artifacts

- Package ZIP SHA-256: `10d96cd387f6dfd846d4a047092614528bba1aa95b790d57db14e92ae3ff8613`
- Harness source SHA-256: `4ef0b2db7133ca59ccf4af6f2e11fd46da0955c868716be5eb6de130193cbf57`
- Results SHA-256: `ec5a8df7c387151f0ad28a9e77105d2bb7c00030eb879841986ead67b983fa49`

## Results

- **Baseline tasks:** the separately frozen attempt-1 implementation matched the sealed result objects, changed paths after JSONPath-to-RFC-6901 normalization, and final-state hashes for all 12 tasks. Its source/results hashes and comparison table are in `../independent_v07_attempt1/review_report.md`. Stage B was opened only after those hashes were received.
- **Reset probes:** 24/24 passed in the independent in-memory harness. Each case dirties one of eight specified environment categories, adds a documented synthetic top-level fixture marker and one idempotency entry, records a mutation trace event, runs a reset function, and records a reset-boundary event. Checks require exact fixture/default restoration, cleared idempotency state, and preserved mutation→reset trace order with sequence numbers and before/after hashes.
- **Cross-app probes:** 6/6 directed requests returned the specified rejection before the invocation-counted target adapter; source/target state hashes were unchanged and the target invocation delta was zero.
- **Negative controls:** 5/5 were detected. Three CRM-01 faults were compared against independently derived result/state; INV-02 used an expected-version gate; the reset control compared every environment field after deliberately leaving `api_requests=1`.

The custodian recalculated the frozen source/results hashes and checked the result counts and pass predicates directly from JSON. It inspected the harness source to confirm mutation and reset events, coordinator call counts, and negative-control comparisons are computed by code rather than hard-coded output rows. The source/result hashes are listed below.

## Limits

This validates that the Stage A contract can be implemented and its specified local checks can pass in a separate, in-memory reviewer harness. The synthetic state marker is test instrumentation, not an application mutation specified by the package. The harness does not call the project simulator, verify its reset implementation, establish process/tenant isolation, or test adaptation behavior for breaking/nonbreaking workflow changes. The `stale_version` negative control is a local version-gate implementation, not a project adapter call. No human reviewer participated.

The cross-app, reset, and negative-control outputs have not been compared with any sealed target because Stage B contains baseline task oracles only. They do not close deployed isolation or parity gates.

## Disposition

**Stage A local contract implementation: pass for the stated synthetic scope.** Baseline derivations match 12/12 sealed targets; reset probes pass 24/24; cross-app coordinator probes pass 6/6; negative controls are detected 5/5. **Project/runtime/deployment gates remain open:** the reviewer did not execute project adapters or a deployed environment. Phase 4 remains in progress.
