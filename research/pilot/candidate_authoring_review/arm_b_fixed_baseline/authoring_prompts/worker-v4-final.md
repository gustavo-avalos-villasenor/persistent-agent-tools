Completed the bounded corrections in [implementation/adapter.py](/tmp/adapt-b-author/workspace/implementation/adapter.py), [implementation/verify_and_run.py](/tmp/adapt-b-author/workspace/implementation/verify_and_run.py), and [implementation/DESIGN.md](/tmp/adapt-b-author/workspace/implementation/DESIGN.md). I read only `../public_inputs` and the existing implementation files; I did not inspect expected outputs, task specs, oracle files, or main research artifacts.

The recursive forbidden-key check and recomputed-digest nested-key probe are in place. The CLI retains `--packets` and records the SHA-256 of the exact packet file used. Records now carry the requested engineering-only labels. The no-write report includes a non-null budget check, and the separate synthetic field-rename report records a CRM-04 simulator failure event with unchanged state.

Rerun results: 12 baseline packets completed; all 12 negative checks passed. UI-channel tasks use the simulator API with `channel="ui"`. Budgets remain unconfigured, and these artifacts are not parity evidence.

**Final SHA-256**

- `adapter.py`: `3bc7f95ec49673badf682acb717dd21357abb22d7099644c85dfba96b0a5402b`
- `verify_and_run.py`: `55331dc26ca187fad6e142ebd882b2e6f08bbee37fd3476ac1ec14e7c2d6e9f1`
- `fixed_b_v1_run.jsonl`: `1c5b8b9739a4215d342fdb732b0178c0d6107921af86b288f3644a3709cac691`
- `negative_no_write_report.json`: `2dfd5db4f1e2a8a6d0c587b4d753cf0caa8d809789932a9e79ce5cad81f79bc6`
- `synthetic_field_rename_failure.json`: `8285cfac418c1956a39ebda24642f8c55dfb935c1451ee74defc83ca063f1855`
- `DESIGN.md`: `cfd7be84d23c541d6e832c150a39b353e0816a0f4f52081be8f05bcf89fca1c5`
- Packet file recorded in run records: `d924b08fa7e9b60b7f5f40e6b07856370afd8e0a19f2057fa8dc6007a7219b7a`

**Unresolved limits:** UI workflows were not exercised through a rendered UI. The run does not establish parity or study-arm results; all budgets remain null.