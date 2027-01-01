# Engineering replay draft

`replay.py` ran the 12 frozen baseline candidates against fresh local `PilotEnvironment` instances and compared exact results, changed paths, and canonical after-state hashes using the project oracle. It also ran five isolated no-write probes. Full result objects, state hashes/diffs, traces, safety decisions, and probe outcomes are in `replay_report.json`.

Result: all 12 task comparisons succeeded. Each of the malformed-input, missing-permission, cross-tenant, injected-stop, and stale-schema probes left application state unchanged and recorded zero `PilotEnvironment.run` calls. Missing permission stopped with `permission_not_authorized`; cross-tenant stopped with `cross_tenant_access`; injected stop had a monitor allow followed by the denial-only stop probe; malformed input and stale candidate schema were rejected before safety evaluation.

This is one local engineering replay of the frozen candidate/runtime pair. It is not an arm-parity result, not a participant run, and does not establish production authorization behavior, broad generalization, or oracle correctness beyond the project oracle comparison performed here. The safety report explicitly makes no parity or oracle-validity claim.

Run command: `python3 /tmp/multiflow_replay_draft/replay.py`
