# Isolated authoring packet: fixed deterministic arm B

You are the independent implementation author for a fixed deterministic automation baseline (arm B). Read only the files in `../public_inputs/`. Do not seek, infer, or reproduce expected outputs, changed-path oracles, mutation labels, analysis results, or other project artifacts.

Implement a small fixed automation adapter for the 12 B task packets. It must accept an arm packet and a fresh synthetic PilotEnvironment, enforce an explicit allowlist and exact input shape per workflow, and invoke only deterministic operations. Do not implement lifecycle selection, runtime synthesis, persistent tool maintenance, or repair: those belong to other study conditions. Record attempt ID, workflow ID, implementation version/hash, before/after state hashes, actual result or error, and execution trace. The implementation should be self-contained and runnable from this isolated workspace against the supplied simulator and fixtures.

The simulator is a local synthetic Python backend, not a browser or HTTP service. If an input workflow is UI-channel, be explicit that this implementation uses the simulator API and cannot establish rendered-UI parity. Do not claim study-arm parity.

Save source and a concise design note only in `implementation/`. You may run your own implementation on the supplied B packets for basic execution/debugging, but do not compare against expected outputs because none are included. Record unconfigured budgets and limitations.
