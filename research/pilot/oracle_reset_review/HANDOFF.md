# External oracle/reset review handoff v0.8

The current Stage A reviewer package is `stage_a_reviewer_package.zip` (bundle v0.8). It contains task contracts, synthetic fixtures, reset/cross-app procedures, an evidence-rich report template, and a hash manifest. It contains no sealed target results.

## Review history

- v0.4 corrected task result contracts and canonical hash encoding after a prior-version target discrepancy.
- v0.5 specified the independent coordinator and six exact ordered cross-app probes.
- v0.6 added state/environment/reset evidence fields.
- v0.7 added structured negative-control fields and explicitly limited its mutation review to reset behavior. An AI implementation matched all 12 frozen task derivations after Stage B comparison and reported 24 reset, six coordinator, and five negative-control passes. Its own review then revealed that Stage A dirty values omitted simulator-supported UI/CSS contract lists and API version state for field renames; v0.7 outputs are in `independent_v07_attempt3/` and do not cover those extra fields.
- v0.8 adds those exact reset dirty values so the next independent contract run covers the full project reset-probe state. The project audit `python3 research/pilot/verify_reset_isolation.py` passed in the custodian's session, but remains project-authored engineering evidence.

The v0.7 package is preserved as `stage_a_reviewer_package_v0.7.zip` (SHA-256 `10d96cd387f6dfd846d4a047092614528bba1aa95b790d57db14e92ae3ff8613`). Prior v0.4, v0.5, and v0.6 ZIPs are also preserved. Current v0.8 Stage A ZIP SHA-256: `b919d0fd8c687de2c06668c85fd25f7663b870597da40476d97bd3e13e651440`.

## Independence boundary

Provide the reviewer only the current ZIP. Do not disclose `sealed_stage_b/oracle_targets.json` or project implementation before task derivations, source hash, reset outputs, negative-control outputs, and report are frozen. After that freeze, the custodian may compare task derivations against Stage B. Stage B contains baseline task targets only; reset/cross-app results are compared against the disclosed contracts.

The v0.8 independent AI implementation is complete; see `independent_v08_attempt3/review_report.md`. Task derivations match 12/12 sealed targets after freeze; the corrected in-memory contract harness passes 24 reset/trace-continuity checks, six coordinator probes, and five negative controls. Prior v0.7 and v0.8 attempt 1/2 artifacts are retained as provenance, including rejected claims. These results are contract-level AI evidence, not human review, project adapter execution, deployed tenant/session isolation, or comparator parity. Hashes establish file identity, not human independence or authenticity.

The next work should compare this independent expected contract against actual project simulator behavior, then build/review distinct study-arm execution and parity. Do not present synthetic contract checks as a human feasibility pilot or confirmatory evidence.

The ZIP is reproducible with `python3 research/pilot/oracle_reset_review/prepare_review_bundle.py`. The builder refuses to overwrite an existing Stage B file if source-derived bytes differ.
