# V8 sequential schema-change repair

This synthetic engineering exercise separates baseline authoring from repair.
The author receives only `stage1_baseline/` first. After its 12 candidates and
report are frozen, `prepare_stage2.py` creates `stage2_repair/` and links the
baseline manifest and candidate hashes. The same author context then receives
the public v2 packets and prior candidates and repairs them. Candidate
execution is prohibited until both stages are frozen.

The custodian protocol was frozen before Stage 1 outputs in
`custodian_protocol.json`. The stage freezer checks candidate shape and exact
catalog operation/channel compatibility, and records that no execution or
oracle comparison occurred before freeze. The custodian evaluation must verify
both freezes and their parent linkage before loading task specs or oracle code.

This is a constrained authoring/revision exercise over a project-authored fixed
catalog. Stage separation is procedural, not OS-enforced. The project runtime,
simulator, and oracle are not independent. The exercise is not runtime LLM
synthesis, an experimental arm, parity evidence, participant research, or a
causal result. It cannot close Phase 4.

## Sequence

1. `python3 research/pilot/candidate_authoring_review/v8_sequential_repair/prepare_stage1.py`
2. Author all baseline packets, then run `freeze_stage_candidates.py` on
   `stage1_baseline/`.
3. `python3 research/pilot/candidate_authoring_review/v8_sequential_repair/prepare_stage2.py`
4. Continue the same author context with only `stage2_repair/`, then freeze it.
5. Run the frozen custodian evaluator and retain every candidate and result.

No cron is configured.
