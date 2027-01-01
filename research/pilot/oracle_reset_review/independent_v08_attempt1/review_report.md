# Stage A v0.8 independent implementation — attempt 1 audit

**Scope:** The AI reviewer states it read only the v0.8 ZIP and worked under `/tmp/v08-review`; it did not inspect project source or sealed Stage B. The custodian independently inspected the submitted source and compared task derivations only after the reviewer supplied hashes.

## Frozen artifacts

- Package ZIP SHA-256: `b919d0fd8c687de2c06668c85fd25f7663b870597da40476d97bd3e13e651440`
- Task derivation source SHA-256: `397e9a4d8543c43512238c2f59ff56e26227270d094fc6b22453aa288dd621da`
- Probe source SHA-256: `76f0e7f0080781c9a245075c944c9d3e4a0707f9b128e64ecc814e58a27631f8`
- Task results SHA-256: `a562770491760a76392e33b9f88ef065b65bf1cbc88aa20a429f10fa47de92f9`
- Probe evidence SHA-256: `205eb02c21991d6785fb67486873edf29a528979a8ea994bdb1e8cfa171179fa`

## Task derivations

After the source/results hashes were frozen, all 12 result objects, changed paths (normalizing the sealed JSONPath notation to RFC 6901), and final-state hashes matched Stage B. The exact task data and comparison status are in `tasks.json` and this report; the Stage B file is not copied into this directory.

## Probe audit

- **Cross-app:** The submitted `attempt(req)` coordinator was invoked for all six directed pairs. It returned the specified rejection before its invocation-counted adapter branch; all six state hashes remained unchanged and invocation counts were zero. This is an in-memory contract coordinator, not the project adapter or deployed isolation.
- **Reset:** Do **not** count the reported 24 passes. In `probes.py`, the `dirty` environment object is constructed but never applied to an app state. The “post-reset” state is assigned directly from the fixture and the “post-reset” environment directly from defaults; no reset function is invoked and the trace entries are synthesized. The three aggregate app-reset rows do the same. This does not demonstrate reset execution or trace-boundary preservation.
- **Negative controls:** CRM-01 omitted-write, wrong-value, and extra-write controls invoke the independent exact result/state checker and are detected. The incomplete-reset control performs a field comparison and detects the dirty `api_requests` field. The INV-02 stale-version control hard-codes `stale_version` and does not invoke a gate or operation, so it is not accepted as executed evidence. Thus 4/5 controls are supported by the submitted code; the complete criterion remains open.

## Disposition

**Partial:** 12/12 baseline task derivations match; 6/6 coordinator probes execute as specified; 4/5 negative controls execute through a checker. **Not passed:** the 24 reset probes and stale-version negative control. The independent review must be corrected with an invoked reset implementation and invoked INV-02 version gate before the expanded reset contract can be accepted. No human, project-runtime, or production validation is established.
