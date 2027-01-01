# Stage A v0.8 independent implementation — accepted contract run

**Review date:** 2026-11-22  
**Scope:** Reviewer reports reading only the v0.8 Stage A ZIP and running under `/tmp/v08-review`. It did not inspect project code or sealed Stage B. The custodian inspected the code and frozen JSON evidence after the report.

## Frozen artifacts

- Stage A ZIP SHA-256: `b919d0fd8c687de2c06668c85fd25f7663b870597da40476d97bd3e13e651440`
- Attempt-3 harness SHA-256: `d3311c22bc9fcdd4a2e58b5c0fe3f9bb956475e26483727e10f3046944b8fe6b`
- Attempt-3 results SHA-256: `86dc314eb8a1ec12ae05cc2cb6c3e1f9c9bac37027e497fcb2cad89406b5f0ad`
- Frozen task derivation source/results: see `../independent_v08_attempt1/review_report.md` (hashes `397e9a4d8543c43512238c2f59ff56e26227270d094fc6b22453aa288dd621da` and `a562770491760a76392e33b9f88ef065b65bf1cbc88aa20a429f10fa47de92f9`).

Attempt 2 is retained in `../independent_v08_attempt2/` as provenance; attempt 3 adds the missing before/after hash fields and continuity assertions. Attempt 1's non-executed reset claims remain rejected.

## Custodian verification

The custodian recalculated the attempt-3 source and results hashes, then checked the frozen JSON evidence and source logic:

- **Tasks:** all 12 independent result objects, normalized changed paths, and final-state hashes match sealed Stage B. Comparison happened after the task derivation hashes were frozen. The sealed file hash remains `41318f902e26f2da6165001ca8243ce81216ecb294da35a7546b9679808e47ac`.
- **Reset probes:** 24/24 pass across all 3 apps × 8 v0.8 dirty categories. Each probe invokes `AppState.reset()` from a dirty state, clears idempotency and transient state, restores the exact fixture/default environment, records a synthetic state marker, and retains ordered mutation, reset-boundary, and reset-complete events. The source and results carry before/after state/environment hashes; continuity predicates pass 24/24.
- **Aggregate app resets:** all three report exact fixture restoration, environment defaults, zero idempotency entries, and ordered reset events.
- **Cross-app:** 6/6 exact directed requests return `cross_app_forbidden`, preserve source and target hashes, and record zero target-adapter invocations.
- **Negative controls:** 5/5 detected: omitted CRM write, wrong persisted value, extra unapproved write, stale INV-02 expected version, and an incomplete reset leaving `api_requests=1`.

The custodian's JSON checks and source inspection confirm that attempt 3 calls its own reset method, coordinator, and result/state checker; the results are not merely hard-coded pass rows. This is still an AI-authored in-memory contract implementation. The reset function is the reviewer's implementation, not the project's; the coordinator is not a real tenant/process boundary, and the harness does not invoke the project adapter.

## Disposition

**Pass for v0.8 synthetic contract implementation:** 12/12 task derivations match sealed targets; 24/24 reset probes and trace-continuity checks pass; 6/6 cross-app coordinator probes pass; 5/5 negative controls are detected. **Not closed:** project-runtime reset/adapter comparison, deployed tenant/session isolation, human review, study-arm parity, participant feasibility, and confirmatory evidence. Phase 4 remains in progress.
