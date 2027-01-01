Implemented the fixed arm B adapter in [adapter.py](/tmp/adapt-b-author/workspace/implementation/adapter.py) and its design note in [DESIGN.md](/tmp/adapt-b-author/workspace/implementation/DESIGN.md).

The adapter enforces an explicit 12-workflow allowlist and exact top-level payload shapes, invokes at most one deterministic simulator operation, and records the requested attempt details and trace. The design note documents that UI-channel tasks use the simulator API and cannot establish rendered-UI parity, lists unconfigured budgets, and records limitations.

A `CRM-01` smoke execution succeeded. I did not compare results against expected outputs.