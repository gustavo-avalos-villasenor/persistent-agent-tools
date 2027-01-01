# Isolated candidate authoring task

You are authoring declarative deterministic-tool candidates from the files in
this handoff directory only. For every packet in `authoring_packets.json`,
produce exactly one candidate JSON object conforming to the packet's
`candidate_artifact_contract` and the allowlisted operation catalog.

Requirements:

1. Match the user's goal and public task-contract row to the catalog operation
   whose `workflow_id` and `channel` match the packet. Copy that operation's
   exact input fields and bindings.
2. Preserve the observed app schema and the packet's candidate/task/application
   identifiers exactly. The runtime requires `artifact_version` 1 for both
   schema observations.
3. Return declarative JSON only. Do not add source code, functions, arbitrary
   operation names, dynamic dispatch, or extra fields.
4. Do not search for or infer expected results, state diffs, final hashes,
   mutation labels, or sealed targets. This authoring task does not include a
   result oracle.
5. Do not execute candidates. Freeze your candidate outputs and hashes first;
   a separate custodian performs shape checks and simulator/oracle comparison.

Save one file per `packet_id` in a new `candidates/` subdirectory. For a
reproducible prompt digest, set `AUTHOR_REPORT.json`'s `prompt_sha256` to the
SHA-256 of the raw UTF-8 bytes of this exact `AUTHOR_BRIEF.md`; the packet data
is separately pinned by `manifest.json` and the resulting authorship manifest.
Do not add unrecorded task-specific instructions. In `AUTHOR_REPORT.json`,
also record model/context identifier, authoring duration and token use if
available, retries/manual edits, and any packet that could not be completed.
Then run `freeze_authored_candidates.py` to check packet shape, exact
workflow-operation/channel compatibility, and public catalog membership, and
to create the hash manifest. Do not execute
candidates before the manifest is frozen. Do not claim arm parity, runtime LLM
synthesis, study outcomes, or successful empirical performance.
