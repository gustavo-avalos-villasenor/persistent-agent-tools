# V8 Stage 2: sequential schema-change repair

You are continuing the same authoring context from Stage 1. The frozen
baseline authorship manifest SHA-256 is `8110ad15ed4b319b83beb142dec0ef5c9211efe4904408d37a5bc3b2422ae7f6`.
Your prior candidate files are in `prior_candidates/`; they must be preserved.

The application has advanced to the observed schema in these 12 packets. Read
the current packet goal, input, schema, and public operation catalog. Repair
each corresponding baseline candidate so it conforms to the new observed
contract while preserving its intended workflow operation and semantics.
Produce exactly one new candidate per packet in `candidates/`; use the new
candidate ID and schema contract from that packet. Do not rewrite prior files.

The change notice is in `CHANGE_NOTICE.md`. No target outputs, expected state,
changed paths, final hashes, task specs, or oracle are supplied. Do not search
for them. Do not execute any candidate.

In `AUTHOR_REPORT.json`, record the same `author_context_id` used in Stage 1,
model (or say it is not exposed), `prompt_sha256` (SHA-256 of raw UTF-8 bytes
of this exact brief), authoring duration/token counts if available (otherwise
null), retries, manual interventions, empty `incomplete_packets`, the exact
`parent_authorship_manifest_sha256` above, and `observed_change_description`.
Freeze the Stage 2 candidates with `freeze_stage_candidates.py` only after all
outputs and the report are complete.

This is a synthetic sequential repair exercise over a fixed declarative
catalog. Do not claim runtime synthesis, study-arm status, parity, or empirical
outcomes.
