# Field-rename engineering replay

The script used one fresh local `PilotEnvironment` per task, applied the functional breaking `field_rename`, renamed only the app's identifier keys in payloads and expected results, then ran the frozen v2 candidate via the frozen v4 `EngineeringOnlyRunner`. It preserved foreign keys and canonical state storage paths. Exact expected results, changed paths, canonical after-state hashes, safety decisions, and execution traces are in `replay_report.json`.

All 12 tasks matched the project oracle. CRM-03 and DOC-04 produced zero state diffs, satisfying read-only no-write checks. Each action's concrete SafetyMonitor decision was `allow / policy_checks_passed`.

This is one local engineering replay after a synthetic mutation. It does not establish study-arm parity, participant behavior, production authorization semantics, or generalization. The report records that Stage A's reset-only mutation document uses inventory `item_code`, while functional `PilotEnvironment` mutation uses `item_sku`; this replay follows the functional mutation requested by the custodian.

Run command: `python3 /tmp/multiflow_v2_replay_draft/replay.py`
