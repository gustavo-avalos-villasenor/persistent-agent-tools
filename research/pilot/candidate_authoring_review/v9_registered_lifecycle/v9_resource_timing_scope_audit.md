# V9.2 resource-timing scope audit

**Classification:** retrospective source/report audit of synthetic engineering data; not a resource-cost result, study outcome, or allocator input.

## What the existing timer records

The frozen `run_v9_2/lifecycle_report.json` contains 48 `coordinator_wall_seconds` observations: 12 baseline validations, 12 baseline registry replays, 12 repair validations, and 12 repair registry replays. Across these 48 in-process calls, the recorded values sum to 0.00876 seconds; the median is 0.000178 seconds, and the range is 0.000154–0.000234 seconds. These sub-millisecond timings are incidental software-path diagnostics, not stable latency estimates. They should not be extrapolated or compared as performance evidence.

Source inspection of `run_registered_lifecycle.py` shows that `time.perf_counter()` starts immediately before `EngineeringOnlyRunner.attempt(candidate, copy.deepcopy(payload))` and stops immediately after it returns. The interval therefore includes the payload deep copy and that runner attempt. It excludes candidate authoring, schema observation, registry resolution and promotion, fixture setup/reset, the before-state snapshot/hash, oracle comparison, trace validation, report serialization, and the overall lifecycle wall time. The 12 stale-v1 pre-dispatch rejections are not timed by this field.

## What remains unknown

The report itself records author model/time/tokens as unavailable, `human_labor_minutes: null`, and `model_api_cost: null`; its coordinator makes no runtime LLM call. There are no measured labor minutes, API charges, compute/infrastructure expenses, full lifecycle durations, or valid observed workload allocations. The registry and report byte sizes are snapshot properties, not resource consumption and not included in the timing observations.

Do not pass these synthetic observations to `allocate_lifecycle_costs.py`, label them as human or model costs, infer a cost-per-success value, or claim break-even. For any future study, add separately scoped contemporaneous records for authoring, validation, admission, lookup/reuse, repair, and shared setup, with a calibrated timer and explicit resource-cost sources. Preserve unknown fields as unknown. This audit does not close LOG-01, PARITY-01, Phase 4, or any Phase 5 gate.

## Provenance

- Lifecycle report: SHA-256 `e7dddde3f66916233aa0e171a24a7ff8dbe056f648df7ffb3d180c10f11003ca`
- v9.2 runner source: SHA-256 `750a2068acea1addc3ad21a122e603033c6d9a27c2f32e5acda38e8fd968b6cd`
- Registry snapshot: SHA-256 `c5a69fd24c9d0ac01a725c138e8dc7522236201b61c06da3af71fe45d6860600`
- No external scholarly source was consulted for this source-level audit.
