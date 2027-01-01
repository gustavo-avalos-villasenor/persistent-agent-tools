Completed the arm-B v1.0 revision in the isolated workspace.

The adapter now enforces exact packet, context, budget, fixture, payload, and batch-row schemas; checks fixture hash and application version against the fresh environment; and records deterministic input provenance. All eight budget values remain null. UI-channel workflows still use the simulator API, so rendered-UI parity cannot be established.

The reproducible script passed 10 negative/no-write cases, each with zero simulator operation events and unchanged state. It also reran all 12 packets on fresh environments, with one operation trace per run, and regenerated the JSONL. This is engineering use of preparation packets; it does not convert them into executable study packets or provide parity evidence.

Files: [adapter.py](/tmp/adapt-b-author/workspace/implementation/adapter.py), [verification and run script](/tmp/adapt-b-author/workspace/implementation/verify_and_run.py), [negative verification report](/tmp/adapt-b-author/workspace/implementation/negative_no_write_report.json), [deterministic run JSONL](/tmp/adapt-b-author/workspace/implementation/fixed_b_v1_run.jsonl), and [design note](/tmp/adapt-b-author/workspace/implementation/DESIGN.md).

SHA-256:

- Adapter: `bf3404d5de5a58da22fb65a967f8142c35e69ce4cceec337cf6ef93dab07898e`
- Verification script: `e204d20d48dffecc13f7b246043f3c191a353d64b244591151830eb6286f98d6`
- Run JSONL: `c08ad05ca4fcf3d422fd72429f9a1e2243271cd865b4d4aa5878cbf8fc8cefa2`
- Negative report: `6da5d9e41dd752a8eee7af029a26e98648ffb2d2f4c97f0d6ee4a196726678e2`
- B packet input: `d924b08fa7e9b60b7f5f40e6b07856370afd8e0a19f2057fa8dc6007a7219b7a`
- Simulator source: `8dbcd31d9260c432876d398080d1298d0d9defb3d74dc6a31e04327e4121d0ed`

No expected results or oracles were consulted or compared. No unresolved limitation beyond the simulator API/UI-channel constraint and null budgets documented above.