# Custodian comparison: independent v0.3 derivation vs sealed target

Date: 2026-11-22 (America/Mexico_City)

## Frozen inputs

- Stage A ZIP SHA-256: 9dee44bd8fafeffd0f8b86c23265b532d40e6ff7fa1d73f5efa8a3d3f3e9ce86
- Stage A manifest SHA-256: d111d03ebfdfc83de0455d66246f1a1c0b19b4ec1cc39a9d95f29b307aeae132
- Sealed Stage B target SHA-256: 41318f902e26f2da6165001ca8243ce81216ecb294da35a7546b9679808e47ac
- Independent v0.3 source SHA-256: bf85007ba2b3f8105df063c8bc09a780e10be3cd2b79561d18873afa58bd39de
- Independent v0.3 results SHA-256: ad4e61eaffec0f7c7ed065a4a555e663f8ef2b63f9f1001ab6aebbe00580080a

The independent artifacts were written and hashed before Stage B was opened. The reviewer did not inspect Stage B. This custodian comparison is post-unseal and must not be described as blind.

## Findings

1. Eleven of twelve final states match after applying the project serializer. The independent reviewer followed v0.3's Unicode-direct canonical hash rule. The project targets were generated with Python's default ensure_ascii=True. Re-serializing the independently derived final states with sorted keys, compact separators, and Python default ASCII escaping matches the sealed hash for CRM-01, CRM-02, CRM-03, CRM-04, DOC-02, DOC-03, DOC-04, and INV-01 through INV-04. The three accent-bearing CRM state hashes were therefore serialization mismatches, not state-content disagreements.
2. DOC-01 has a real contract/target state disagreement. v0.3 said a new document defaults to draft; the task is "Submit" and the sealed target has status=submitted. The target also has audit_seq=1. The Stage A contract is corrected to require submitted in v0.4; the pre-unseal discrepancy remains part of this audit record.
3. The public v0.3 response envelopes were newly invented and did not match the existing task result contracts. v0.3 imposed a generic {ok, workflow_id, result} wrapper and full-record result values. The sealed task specifications instead use distinct task-level objects: created, before/after, rows/normalized, submitted, updated, link, and updated_skus. This is a specification-version incompatibility introduced by the v0.3 reviewer pack, not evidence that the independent implementation failed its disclosed contract. v0.4 documents these operation-specific result shapes.
4. Changed-path notation differs but denotes the same locations. v0.3 requested RFC 6901 pointers; the frozen targets use JSONPath-like $.a.b prefixes. Each derived pointer maps one-to-one to the corresponding target prefix. v0.4 retains RFC 6901 for reviewer output and records the mapping in the comparison procedure.
5. The independent reviewer could not operationalize cross-app requests from the contract. The six v0.3 pairwise records are model-only because the contract did not specify an operation or rejection code. v0.4 must define these synthetic requests before another review; no v0.3 isolation check is counted as an observed pass.

## Disposition

The comparison confirms broad agreement on task state semantics but does not validate the old oracle independently: the reviewer used a self-authored model, not the project application/reset implementation. Preserve the v0.3 derivation and this discrepancy record unchanged. Use v0.4 for a fresh independent implementation. Compare it only after that new implementation and report are frozen. Keep the original sealed targets unchanged unless a later explicit discrepancy review justifies a versioned correction.
