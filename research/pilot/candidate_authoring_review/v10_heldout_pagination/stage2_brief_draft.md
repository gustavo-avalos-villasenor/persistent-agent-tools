# Stage 2 author brief draft

Controller draft for release after Stage 1 is frozen. Provide the author
with the baseline materials, the frozen baseline plan, and the public
changed contract. Withhold baseline evaluation results and fixtures.

## Assignment

The host now observes `crm-customers-list-v2`. The capability signature
and the task `CRM-PG-01` stay the same. Only the response envelope has
changed. The records array is now at `/data/results` and the opaque
continuation is now at `/pagination/continuation`.

Update the plan's `contract_id` to the observed ID. Update the lookup
instructions for the records and continuation from their v1 paths
(`/items` and `/next_cursor`) to the published v2 paths. Preserve the rest
of the JSON plan, including task identity, declared types, all other
lookups, output shape, call arguments, budgets, control flow, and failure
codes. Review compares decoded plan structure. JSON key order and
whitespace can differ.

Submit `candidate.json`, `design.md`, and `authorship.json` in the
provided output directory. Describe the changed paths and identify the
baseline artifact you were given. Record available timing, token counts,
model identity, and material use, with missing values represented as JSON
null. The custodian records the ancestry and hashes before any execution.
