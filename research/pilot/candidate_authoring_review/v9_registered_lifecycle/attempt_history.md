# V9 runner attempt history

- Attempt 1 stopped in source verification because the runner looked for v8 parent candidate hashes in the candidate freeze manifest. No registry was created and no candidates ran.
- Attempt 2 passed byte verification, initialized an empty registry, and stopped before candidate execution because the runner treated the DSL `task_id` as a workflow key. The workflow-specific pilot specification is keyed by packet `workflow_id`. The empty registry and original manifest are preserved as `attempt_1_preflight_failure_registry.json` and `attempt_1_manifest_preflight.json`.
- Attempt 3 stopped during input verification because the README changed after its hash was frozen. No candidate ran.
- V9.1 fixes both source references and pins all inputs anew before another execution.
- Attempt 4: corrected v9.1 runner refused to overwrite the partial registry created by attempt 3. No candidate ran. A fresh output namespace and manifest are used for v9.2.
