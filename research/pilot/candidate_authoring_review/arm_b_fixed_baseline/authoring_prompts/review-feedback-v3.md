Independent critical review of arm-B v1.0 after revision 2:

Keep authoring only in /tmp/adapt-b-author/workspace and read only ../public_inputs plus existing implementation/. Do not inspect expected outputs, task_specs.json, oracle files, or the main research workspace.

The last revision fixed hash validation and batch rows, but these gaps remain:

1. Validate the exact `task_context` field set and reject nested evaluation-only fields (expected_result, changed_prefixes, oracle, mutation_class, held_out_label, acceptance_label), even if a modified context digest is recomputed.
2. Validate the exact `budget_configuration` key set and require every value to remain null in this preparation packet. Validate baseline fixture path/hash and application_version against the fresh environment's actual fixture before dispatch.
3. Add input provenance to the run artifact: B packet file SHA-256, simulator source SHA-256, fixture hash/version per attempt, and adapter source SHA-256. Keep output deterministic (no timestamps).
4. Add a reproducible negative/no-write verification script and machine-readable report. Cover altered context digest, extra context field with recomputed digest, extra packet field, wrong fixture/app version, wrong environment app, malformed CRM-04/INV-04 batch rows and duplicate IDs. For each, prove zero simulator operation events and unchanged state. Do not rely on an unrecorded manual probe.
5. Rerun all 12 successful packet executions on fresh environments, one operation trace each, and regenerate the deterministic JSONL. State explicitly this is engineering use of preparation packets, not a conversion of them into executable study packets or parity evidence.
6. Keep the UI-channel simulator API limitation and all null budgets explicit.

Do not modify ../public_inputs. Do not consult or compare expected task results. Report exact hashes and any unresolved limitation.
