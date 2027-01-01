# V7 custodian results summary

The pre-output protocol and source hashes are recorded in
`custodian_protocol.json` and `custodian_manifest.json`. The run report is
`v7_semantic_evaluation.json` (SHA-256
`3a3877cf1f692f935821e0a07ca2810abef7f75ef77a480c4f1f0d091c8c748c`). It
records 24/24 candidate/schema cases matching the local project oracle and
12/12 stale-v1 pre-dispatch rejections. All candidate executions had valid
traces and one simulator call; stale attempts made zero simulator calls and
left state unchanged.

`authoring_equivalence_audit.json` (SHA-256
`3b56a29206ea8da1e8888df557344359d0c4fc404030bd06748a6acec4361b51`)
compares all 24 v7 candidates with the previous v4 baseline and v5 renamed
candidate sets. Each is structurally identical after excluding `candidate_id`;
that identifier is the only differing field. This is constrained reconstruction
of existing fixed-catalog mappings, not new operation semantics.

Limitations: the author was told to use only the public packet directory, but
filesystem isolation was not enforced. Model identity, authoring time, and
token counts were unavailable. The evaluator and oracle are project-authored;
the result is neither independent validation nor study-arm, parity, participant,
cost, or causal evidence. Baseline and renamed candidates were authored in one
batch, so the stale-candidate check is not a temporal repair result.
