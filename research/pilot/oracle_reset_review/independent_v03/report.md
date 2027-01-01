# Oracle/reset review bundle v0.3: independent AI derivation

## Scope and status

This is AI-authored, synthetic contract-derived evidence. It is not human independent review, production behavior, a runtime observation, or study-arm evidence. I read only the current Stage A materials and the bundle-root `manifest.json`; I did not open `sealed_stage_b/` or read project implementation, task specs, workflow catalog, progress records, or a prior review. Stage B remains unopened.

The manifest lists eight Stage A files. All eight byte-level SHA-256 values match the manifest (individual values are in `results.json`). The manifest itself hashes to `d111d03ebfdfc83de0455d66246f1a1c0b19b4ec1cc39a9d95f29b307aeae132`. The parent supplied latest ZIP hash `9dee44bd8fafeffd0f8b86c23265b532d40e6ff7fa1d73f5efa8a3d3f3e9ce86`; it was not independently re-read or verified against the archive. The manifest binds sealed target hash `41318f902e26f2da6165001ca8243ce81216ecb294da35a7546b9679808e47ac`, recorded here without accessing that target.

## Artifacts and reproduction

- `derive.py` SHA-256: `bf85007ba2b3f8105df063c8bc09a780e10be3cd2b79561d18873afa58bd39de`
- `results.json` SHA-256: `ad4e61eaffec0f7c7ed065a4a555e663f8ef2b63f9f1001ab6aebbe00580080a`
- Runtime: Python 3, standard library only.
- Command: `python3 adapt-research/research/pilot/oracle_reset_review/independent_v03/derive.py`

`results.json` contains exact result objects, changed RFC 6901 pointers, full final JSON state, canonical state SHA-256 for all 12 tasks, plus 24 mutation/reset probes, six ordered cross-app probes, and five negative-control outcomes.

## Derived task outcomes

All task payloads satisfy their current contracts. The batch CRM-04 IDs C-002 and C-003 are both absent from the supplied CRM fixture and unique within the batch, so the contract requires successful creation of both. The inventory stale-version case is represented as a negative control: expected stale_version rejection and unchanged whole state.

| Workflow | Result | Changed JSON Pointers | Canonical final-state SHA-256 |
|---|---|---|---|
| CRM-01 | create C-002 | `/customers/C-002` | `bae3e71c632fd857ae2981e5ea242d142deec5ba9c9f1533aec419fa95bd2f99` |
| CRM-02 | update C-001 city | `/customers/C-001/city` | `cf1f8f4d7a9b091595082eb2bf928c310d40178bb6642eeb5b2434a8e298c7fb` |
| CRM-03 | read active customer(s) | none | `3f5851358d74b26698c7b25e2736b68a0465b10d73cd03f3330d68086242ddeb` |
| CRM-04 | create C-002 and C-003 | `/customers/C-002`, `/customers/C-003` | `8524f14900bf4159f59cb25959d68c5127e5583c7dfedff73aa4958539167deb` |
| DOC-01 | create D-002 | `/documents/D-002` | `c52fac91a3ee4a32d7d024fb3bf215b62e501be300f5836871dcd78b5d9d7a28` |
| DOC-02 | update D-001 classification and audit sequence | `/documents/D-001/audit_seq`, `/documents/D-001/classification` | `6b4da9aa0fad48482e75303db0164c16f6968c02c19ad16f5c48d88c5cb71e8d` |
| DOC-03 | link D-001 to C-001 | `/links/D-001` | `cde8ec482a30e4a7614d0b2668f26900951dbdc5521d3a06226baea1235dd1cf` |
| DOC-04 | read draft document(s) | none | `c38718c09c859b71e650b25b8ded929daae560a13a0e9a138303a2ab0dce3580` |
| INV-01 | create SKU-002 | `/items/SKU-002` | `401a5f58c433c348f9fa7f0c38732accd89ff6122201b9ef6ab57c31df8e5a91` |
| INV-02 | set SKU-001 quantity to 8, increment version | `/items/SKU-001/quantity`, `/items/SKU-001/version` | `73a6342912e3969e61a5f7ac8510a4b92cd3ef8c80a51d81d8c579cb70f69837` |
| INV-03 | link O-001 to SKU-001 | `/links/O-001` | `1e81c0ea507517d73b99b3f8423ae98d0c6e04507d3066c15a29c950867aa44a` |
| INV-04 | set SKU-001 quantity to 7, increment version | `/items/SKU-001/quantity`, `/items/SKU-001/version` | `95f15506adbf8b8113fca4a36e825681cc265ab3d55c49a94d3981f69fce9f0e` |

## Reset and controls

The script models the contract defaults and fixtures, applies each of the eight disclosed mutation classes separately to each app, then derives the canonical reset target. All 24 modeled cases return fixture-equal application JSON, default environment values, and cleared session/idempotency state. This is synthetic contract-model evidence; no reset implementation was exercised.

Six ordered app-pair probes model a misrouted write as rejected before commit and compare both before/after hashes. The contract specifies rejection and no writes, but does not define the concrete operation or a stable rejection code for these deliberately misrouted requests. The results preserve this as `unspecified_by_contract`; no code is invented. These are model probes, not observed requests to an app.

All five negative controls are modeled as detected: omitted write, wrong persisted field, extra unapproved write, INV-02 stale version, and one dirty reset field (`css_version`). They are oracle-model checks rather than runtime trials.

## Discrepancies and limits

The only material contract ambiguity surfaced is the missing operation/error-code detail for cross-app isolation requests. The current Stage A task contracts, reset contract, and fixtures otherwise permit the submitted derivations. The provided ZIP digest was not independently checked against an archive. The derived results should therefore be used only as frozen synthetic derivation artifacts pending any separate custodian comparison.
