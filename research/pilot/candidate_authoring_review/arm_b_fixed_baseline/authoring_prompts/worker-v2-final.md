Implemented the fixed arm B v1.0 review changes in the isolated workspace.

The adapter now validates the exact packet fields, version, status, nonempty attempt ID, and context digest using sorted keys, compact separators, UTF-8, and `ensure_ascii=False`. `load_packets` requires exactly one packet per fixed workflow and unique attempt IDs. CRM-04 and INV-04 batches receive exact nested row, type, nonempty-list, and duplicate-ID checks before dispatch.

All 12 supplied packets ran on fresh synthetic environments and are retained in [fixed_b_v1_run.jsonl](/tmp/adapt-b-author/workspace/implementation/fixed_b_v1_run.jsonl). Each succeeded with exactly one operation event. I also checked representative rejection cases: modified context, extra packet field, and duplicate IDs in both batch workflows. Each was rejected with no trace event and no application-state change.

Updated [DESIGN.md](/tmp/adapt-b-author/workspace/implementation/DESIGN.md) to document the controls, simulator API limitation for UI-labelled tasks, null budget fields, and scope limitations. No expected outputs were inspected or compared.

SHA-256:

- [adapter.py](/tmp/adapt-b-author/workspace/implementation/adapter.py): `1b9a7b16e6a7260455bea39a07574d3afa1ee374692be231e513f8b706990fb6`
- [DESIGN.md](/tmp/adapt-b-author/workspace/implementation/DESIGN.md): `9b219b613d73a6df67df95a6e7ed609a66e1f85878dccf1cb33252e80e775562`
- [fixed_b_v1_run.jsonl](/tmp/adapt-b-author/workspace/implementation/fixed_b_v1_run.jsonl): `ee66d9b4acd89ff9197e8bc26eb66359b4840babb8c4d4095253aa0197705d0b`

Unresolved limitation: UI-labelled workflows still execute through the local simulator API, so this run cannot establish rendered-UI parity.