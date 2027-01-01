# Author brief: Stage 1 baseline tool

**Superseded draft:** do not distribute or execute this brief. The current
candidate schema pins most behavior and leaves only response-path mapping;
`reviewer_critique.md` requires a generic compositional IR before authoring.

You are given the public workflow and v1 API contract in
`public_contract_v1.md`, the candidate schema in
`candidate_artifact_schema_v1.json`, and the interpreter semantics in
`interpreter_contract_v1.md`. Design a deterministic, reusable read-only tool for
the paginated customer-directory workflow. Do not assume a fixed dataset or
page count. Follow the contract's request limit, exact output shape, cursor
rules, sorting, and fail-closed behavior.

Submit:

1. A data-only candidate artifact that maps the public task and API contract
   to a deterministic execution plan.
2. A short design note explaining how the plan handles terminal cursors,
   repeated cursors, malformed responses, HTTP failures, and request limits.
3. A machine-readable authorship report with the model/agent identity, start
   and finish times, input/output token counts if available, files read, and
   any unavailable fields left explicitly null.

These files must be hash-frozen and present in the isolated author workspace
before the task starts. Until then, treat this brief as a task design only; do
not invent a candidate format or begin coding.

Do not run the candidate, query the evaluator, search for expected outputs, or
modify any project source. Freeze the candidate bytes and report first. The
custodian will reveal no v2 contract until this stage is frozen.
