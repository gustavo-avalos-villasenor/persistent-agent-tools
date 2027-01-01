# V8 Stage 1: baseline candidate authoring

You are a fresh author in a temporally staged synthetic workflow-tool exercise.
For each of the 12 packets in `authoring_packets.json`, produce exactly one
candidate JSON object matching its `candidate_artifact_contract` and public
operation catalog. These are baseline schema observations only.

Use the catalog operation whose `workflow_id` and `channel` match the packet;
copy the exact app schema, identifiers, input fields, operation name, and
bindings. Return declarative JSON only. Do not add code or extra fields. Do not
search for task specs, expected outcomes, changed paths, final hashes, later
schema versions, or any Stage 2 materials. Do not execute candidates.

Save one file per `packet_id` in `candidates/`. In `AUTHOR_REPORT.json`, record
`author_context_id`, `model` (or state that it is not exposed), `prompt_sha256`
(the SHA-256 of the raw UTF-8 bytes of this exact file), authoring duration and
token counts if available (otherwise null), retries, manual interventions,
and incomplete packet IDs. Leave `incomplete_packets` nonempty if any packet
is unfinished. Freeze the baseline set with `freeze_stage_candidates.py`.

This is constrained design-time authoring from a fixed catalog. Do not claim
runtime synthesis, repair, study-arm status, parity, or empirical outcomes.
