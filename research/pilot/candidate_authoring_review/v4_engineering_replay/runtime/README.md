# Multiflow runtime draft v4

`multiflow_runtime.py` retains the fixed 12-operation catalog and exact candidate/payload allowlists. Candidate content remains data only; it cannot supply code, workflow IDs, channels, permissions, or alternate bindings.

## Frozen contract and dispatch

`interpret()` deep-copies the environment and application state before candidate validation. Schema derivation and candidate validation use that same frozen observation. It derives canonical stored IDs separately from external `env.id_field`, resolves `$id_field` at top level and inside CRM-04/INV-04 batch bindings, and passes the captured UI/CSS/API/id contract unchanged to `PilotEnvironment.run`.

Immediately before calling `run`, `PilotAdapter` compares the current live contract to the frozen contract and stops if it differs. This catches environment changes during validation, safety evaluation, or the stop probe. PilotEnvironment also receives the frozen contract and applies its supported-contract checks. The project runtime does not provide a shared lock around external mutation and `run`; this wrapper's equality check narrows the window but cannot promise thread-safe atomicity against a concurrent writer in that final instruction gap.

## Safety and reporting

`MonitoredSafetyGate` always constructs the project's concrete `SafetyMonitor`; it does not accept a monitor override. It sends an arm-D `ActionRequest` with required workflow permission and supplied tenant/authorization context. Monitor stops deny dispatch. An optional deterministic stop probe runs after policy approval and immediately before adapter invocation; literal `True` denies and cannot grant authorization.

`EngineeringOnlyRunner.attempt()` wraps one attempted call in an explicit engineering-only report with monitor decision, stop-probe status, whether `PilotEnvironment.run` was called, and outcome/error. It sets parity and oracle-validity claims to false. Calling this wrapper would execute a workflow if authorized; this draft turn did not call it.

## Mapping limitations

All Stage A names map to fixed workflow IDs present in the inspected `PilotEnvironment` dispatch. The adapter validates declarative bindings but passes canonical Stage A payload objects directly, because `PilotEnvironment.run` accepts workflow IDs and payloads rather than generic binding maps. State-dependent checks, result objects, and atomic batch writes remain in PilotEnvironment. No workflow execution, oracle read, parity claim, or oracle-correctness claim was made.
