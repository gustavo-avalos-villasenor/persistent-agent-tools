# V7 AI authoring handoff

**Status:** oracle-free design packets generated; no new AI-authored candidate
has been received or executed. This is a handoff artifact, not evidence that
the D study arm exists.

`authoring_packets.json` contains 24 packets: one for each of 12 public task
contracts under each of two observed application schemas. It includes only the
task goal, its supplied input, the relevant public task-contract row, the
observed schema, and the public allowlisted operation catalog. The v2 packet
shows the observed identifier field but deliberately does not tell the author
why the schema differs. It contains no expected result, state path, final
state hash, mutation label, task-spec oracle, or sealed Stage B target.

The builder uses the Stage A public task inputs and contracts, the frozen v6
allowlist runtime, and the synthetic environment to observe schemas. A
separate author should receive only this directory and return one declarative
candidate JSON object per packet, plus a brief report naming the model/context,
prompt hash, output hashes, and any manual intervention. Do not provide the
author with the builder source, simulator, test oracles, or custodian target
files. After outputs are frozen, a custodian can check candidate shape and
execute them in the simulator, then compare with sealed targets; retain
disagreements and failed candidates rather than rewriting them after oracle
disclosure.

The author should set `AUTHOR_REPORT.json`'s `prompt_sha256` to the SHA-256 of
the raw UTF-8 bytes of `AUTHOR_BRIEF.md`; the packet data hash is pinned
separately. After receiving all outputs, freeze their shape and hashes without
execution; the freeze step checks exact workflow-operation and channel
compatibility as well as catalog membership. Run from the project root:

```bash
python3 research/pilot/candidate_authoring_review/v7_ai_authoring_handoff/freeze_authored_candidates.py
```

The operation catalog is fixed and narrow. Candidate JSON selects an
allowlisted operation and bindings; it cannot add executable code or a new
adapter. This handoff therefore tests constrained AI authoring of deterministic
tool artifacts, not autonomous discovery of arbitrary APIs or a runtime LLM
synthesis service.

Rebuild the packet set from the project root with:

```bash
python3 research/pilot/candidate_authoring_review/build_v7_authoring_packets.py
```

The manifest pins the generated packet file and all source inputs, including
the builder. The packet builder does not read `research/pilot/task_specs.json`
or sealed oracle targets.
