# Author brief: Stage 2 contract-change repair

**Superseded draft:** do not distribute or execute this brief. The v10
candidate artifact must first be redesigned as a generic compositional plan;
see `reviewer_critique.md`.

This stage may be opened only after Stage 1 candidate bytes and the authorship
report are hash-frozen. You now receive `public_contract_v2.md`,
`candidate_artifact_schema_v2.json`, and the exact frozen Stage 1 candidate.
The task semantics, request contract, and output
contract are unchanged; only the response-envelope paths changed.

Repair the deterministic candidate to support the v2 response while preserving
its v1 artifact as immutable history. Do not inspect or execute the evaluator,
query expected outputs, or change the generic interpreter. If the frozen
interpreter cannot express the repaired mapping, report that as a design
limitation rather than adding a task-specific escape hatch.

Submit a new candidate artifact, a concise change rationale, and a machine-
readable report with model/agent identity, start/finish timestamps, token
counts when available, files read, and unavailable fields left null. Freeze
the repaired bytes and report before custodian evaluation. Evaluation must
include the stale-v1 no-partial-result case and the v2 candidate on fresh
datasets. Stage 2 is not an independent-review task.
