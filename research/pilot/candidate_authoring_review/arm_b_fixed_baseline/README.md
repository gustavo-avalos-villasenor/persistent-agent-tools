# Fixed baseline B packet adapter

## Authoring and evaluation boundary

The implementation was produced through an isolated Codex authoring sequence with only the 12 arm-B preparation packets, their synthetic fixtures, and the local simulator source. The authoring contexts were not given `task_specs.json`, expected outputs, state-diff oracles, mutation labels, or the main research tree. Their briefs and final reports are preserved under `authoring_prompts/`; source, inputs, execution logs, and hashes are preserved under `workspace/` and `public_inputs/`.

After the authoring package was frozen, the custodian compared the 12 baseline runs against the project task oracles in `custodian_oracle_review.json`: 12/12 exact result/state comparisons passed, with one successful operation trace per run. A separate run through the functional breaking field-rename path showed the fixed CRM-04 packet fails with `API contract drift` and no application-state change. The author also recorded 12 malformed-input/no-write probes; the custodian additionally verified a recomputed packet digest cannot bypass a nested forbidden-key check.

## Scope

This is an engineering test-double adapter, not the protocol's B study arm. It forwards to the same in-process `PilotEnvironment.run` implementation used by project engineering checks; it does not implement an independently authored automation runtime. Workflows labelled `ui` still call the Python simulator API, not a rendered browser. The authoring and custodian runs establish neither rendered-UI parity nor parity with M/A/C/D, cost, latency, labor, human validation, or causal outcomes. Packet budgets are null. All records explicitly set `claim_eligible_as_arm_result=false`.

From `workspace/`, reproduce the author artifacts with:

```sh
python3 implementation/verify_and_run.py
```

From the project root, rerun the separate custodian comparison with:

```sh
python3 research/pilot/candidate_authoring_review/arm_b_fixed_baseline/custodian_oracle_replay.py
```

The B packet snapshot and simulator snapshot are byte-pinned copies of project inputs. They are kept to reproduce the author's bounded execution and do not replace the project source of truth. `artifact_manifest.json` records hashes for the package files other than itself.
