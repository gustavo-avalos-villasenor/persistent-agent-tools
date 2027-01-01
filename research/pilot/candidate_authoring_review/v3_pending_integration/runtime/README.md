# Multiflow runtime draft v3

`multiflow_runtime.py` defines an exact catalog for all 12 Stage A operation names. The catalog fixes each operation's application, PilotEnvironment workflow ID, payload fields, bindings, and channel. Candidate JSON cannot supply code, workflow IDs, channels, permissions, or alternate bindings.

Schema validation distinguishes the storage schema from the external contract. It verifies fixture/state rows against canonical stored identifier keys (`customer_id`, `document_id`, `sku`) and the complete entity field sets. It then derives the candidate's external schema from live `env.api_version` and `env.id_field`. The catalog uses an `$id_field` sentinel that is resolved against this observed contract for operation fields and bindings, including `records[*]` for CRM-04 and `updates[*]` for INV-04. A field rename therefore requires a matching candidate schema, top-level ID fields, and nested batch ID fields.

The interpreter checks payload keys and types and prevalidates nested batch shapes and duplicate identifiers before authorization. It snapshots the exact live UI/CSS/API/id contract before the safety gate and passes that contract to `PilotEnvironment.run`. The runtime remains responsible for rejecting stale contracts, state-dependent IDs/references/status/version/conflict errors, and atomic writes.

`MonitoredSafetyGate` always constructs the project's concrete `SafetyMonitor` and invokes its `evaluate(ActionRequest(...))` policy for arm D; callers cannot inject or replace the monitor. Tenant and permission context are caller-supplied; missing or mismatched context or permission stops dispatch. Select operations are read-only; other listed operations are reversible writes. The optional deterministic `stop_probe` runs after monitor approval and immediately before `run`; literal `True` stops the call and cannot grant permission.

## Mapping limitations

All Stage A operation names map to their corresponding fixed workflow IDs, and the inspected `PilotEnvironment._dispatch` contains all 12 workflow branches. The dispatch API accepts canonical Stage A payload keys rather than declarative bindings, so bindings are verified by the interpreter while `PilotEnvironment` receives the already validated payload. The batch adapter does not consume nested binding objects; those objects define/validate external field resolution, and PilotEnvironment performs its own whole-batch validation before writes. This is a workflow-ID adapter rather than a generic argument-binding engine.

No workflows were run and no expected-result/oracle data was read. This draft makes no oracle-correctness or integration-validity claim.
