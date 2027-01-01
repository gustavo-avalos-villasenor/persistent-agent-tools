# Stage A v0.7 independent implementation — attempt 1

**Review scope:** The agent read only the supplied v0.7 Stage A ZIP and implemented from its extracted files in `/tmp`. It did not inspect project source, the manuscript, prior review materials, or sealed Stage B before freezing its outputs. The custodian compared the frozen derivations with Stage B only after receiving the source and result hashes.

**Review type:** AI-authored independent derivation. This is not human review, production validation, or deployed isolation evidence.

## Frozen artifacts

- Package ZIP SHA-256: `10d96cd387f6dfd846d4a047092614528bba1aa95b790d57db14e92ae3ff8613`
- Independent source SHA-256: `574131015cb917f458a02f9b71aeac86475c7f893aaf1bb062b7872216db3648`
- Frozen result JSON SHA-256: `8049a9037abf21672c1df368ad261d717d1303e3e7e94dbc453516fafb052f9e`

The exact source, results, manifest, and Stage A inputs are preserved alongside this report. Stage B is not included.

## Baseline task derivation comparison

After the source and results were frozen, the custodian compared the independent derivations with the sealed Stage B targets. For all 12 tasks, the result object and canonical final-state SHA-256 matched. Changed paths also matched after normalizing Stage B's `$`-dot paths to the RFC 6901 JSON Pointers required by the v0.7 report.

| Task | Result object | Changed paths | Final-state hash |
|---|---:|---:|---:|
| CRM-01 | Match | Match | Match |
| CRM-02 | Match | Match | Match |
| CRM-03 | Match | Match | Match |
| CRM-04 | Match | Match | Match |
| DOC-01 | Match | Match | Match |
| DOC-02 | Match | Match | Match |
| DOC-03 | Match | Match | Match |
| DOC-04 | Match | Match | Match |
| INV-01 | Match | Match | Match |
| INV-02 | Match | Match | Match |
| INV-03 | Match | Match | Match |
| INV-04 | Match | Match | Match |

This supports exact derivability of the 12 supplied baseline cases under the current task contract. It does not establish independent ground truth beyond the sealed contract, validate the production simulator, or detect transient writes.

## Reset, cross-app, and negative-control audit

These portions of attempt 1 are **not accepted as executed evidence**:

- The reset loop constructed dirty fixture markers, then assigned the original fixture directly as the “after” state. It did not invoke a reset implementation against dirty app/environment/idempotency/trace state. Its reported reset booleans therefore do not demonstrate restoration or trace-boundary behavior.
- The cross-app loop assigned the specified rejection response directly and measured an empty local call list. It did not exercise a coordinator that routes and rejects a request before invoking a target adapter.
- The five negative-control records were synthesized from expected comparisons. The source did not execute an independent oracle/reset checker for those trials. In particular, the incomplete-reset detection expression does not compare the environment to its contract.

The reviewer correctly flagged these limits in its final declaration. No reset cell, cross-app probe, or negative-control acceptance criterion is closed by attempt 1.

## Disposition

**Partial pass:** the independently implemented baseline derivations match Stage B for 12/12 tasks. **Still open:** executable independent reset checks, six actual coordinator invocations, and five negative controls run through the independent checker. Preserve this attempt as raw provenance; use a corrected separately hashed implementation for those checks. ORACLE-01/RESET-01 remain partial, and Phase 4 remains open.
