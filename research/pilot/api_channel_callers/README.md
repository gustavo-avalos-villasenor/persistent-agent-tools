# API caller engineering matrix

**Status:** synthetic engineering only. These files do not instantiate study
arms, establish comparator parity, or close any phase gate. They cover only
CRM-04 and INV-04, the two API-channel tasks supported by the local service.

## Frozen shared inputs and limits

- `task_inputs.json` contains the two common task goals and payloads; it has no
  expected outputs, state hashes, or mutation labels.
- `engineering_limits.json` caps each HTTP request at five seconds, sets zero
  application retries, and restricts requests to loopback. These are
  engineering execution limits. Model, compute, human-time, and study budgets
  remain null.
- `caller_protocol.json` declares the intended B/C/D engineering behavior and
  unresolved study configuration.
- Every client report hashes its caller, shared HTTP helper, inputs, and
  engineering limits. Server reports hash the API/contracts/runtime inputs.

## Caller distinction

| Label | Implementation | Frozen behavior | Engineering observation |
|---|---|---|---|
| B fixed | `caller_b_fixed.py` | Embedded v1 identifiers/version; never reads a new contract or modifies itself. | Both tasks pass baseline; both reject the changed contract before dispatch. |
| C supplied | `caller_c_supplied.py` | Starts with `c_supplied_tool_v1.json`; a deterministic fixture maintainer reads the public contract and writes a separate persistent state file. | Both tasks pass baseline and changed contracts; the frozen v1 file is preserved and maintenance deltas are recorded. No person or assigned LLM performs the maintenance; minutes remain null. |
| D lifecycle engineering | `caller_d_lifecycle.py` | Reads the contract, checks the required string identifier at the known batch-item path, deterministically derives a mapping, registers by exact schema digest, and selects that candidate. Full JSON Schema validation is not performed by D; the API server validates the submitted payload. | Baseline candidates stay registered; v2 candidates are added after change; an exact-contract replay reuses both v2 candidates and the API idempotency key prevents repeat writes. No LLM generation or general repair is implemented. |

All six caller/scenario executions use separate fresh server instances and
state. D's second changed-contract replay occurs in the same server instance
as its first changed run. The server changes state only through its public task
execution route; the test mutation is a CLI startup action, not a client
route.

## Reproduction

Run commands from this directory. For each pair below, start the server in a
separate terminal using the exact arm, scenario, and report path, run the
matching caller command, then stop that server. Use port `8775` for each
sequential instance. Start from clean transient state by removing
`runs/c_supplied_tool_state.json` and `runs/d_candidate_registry.json`; keep
`c_supplied_tool_v1.json` unchanged. Run B, C, and D in baseline, then changed
order. For D changed, run both changed caller commands before stopping the
server; copy the server report after the first command to
`runs/D_changed_server.json`, and the final four-attempt report to
`runs/D_changed_replay_server.json`.

Example changed D server:

```sh
python3 ../local_pilot_api.py --port 8775 --assigned-arm D \
  --mutation field_rename --change-kind breaking \
  --report runs/D_changed_live.json
```

```sh
python3 caller_d_lifecycle.py --scenario changed \
  --output runs/D_changed_client.json
cp runs/D_changed_live.json runs/D_changed_server.json
python3 caller_d_lifecycle.py --scenario changed-replay \
  --output runs/D_changed-replay_client.json
cp runs/D_changed_live.json runs/D_changed_replay_server.json
```

After preserving the reports, run:

```sh
python3 audit_api_channel_callers.py
```

The custodian auditor reads the project task oracle only after the client/server
reports are frozen. It verifies outputs, final state hashes, stale B no-write
behavior, C artifact lineage, D registry hashes/reuse, clean starting state,
shared input hashes, source hashes, and evaluator-data separation. Passing this
audit is local project-oracle engineering evidence only.

The follow-up same-context review is `source_review_same_context.md`. It
corrects the scope of D's contract check and records remaining parity and
independence limits. It is not an independent reviewer report.

**Failure-path follow-up (2026-11-23):** source review found C's caller let a
transport exception abort before persisting an already completed maintenance
update, and its report had no separate maintenance/execution status. C now
records the update first, catches per-workflow execution exceptions, and
reports maintenance completion separately from task completion. The
post-freeze auditor runs an isolated negative probe with HTTP 400 responses;
it verifies both v2 mappings and both history events persist while execution
is reported failed. This probe uses mocked transport and is not a new server
run. Historical baseline/changed C reports remain unchanged and retain their
original caller hash (`d2e94e0e…7998e9`); they were captured before this fix.
The source-hash audit explicitly checks the frozen historical hash, while the
new negative probe checks current failure-path behavior. Regenerating those
reports requires a runnable API server; loopback binding was denied in this
session. The auditor passes 64/64 checks, including this probe, but is still
same-context custodian code and does not change parity or study-arm status.

## Limits

These three callers were authored in the same project context. C maintenance is
automated fixture logic rather than measured assigned-system work. D derives a
single field mapping from a known schema; it has no LLM, held-out authoring,
general candidate semantics, repair policy, or resource accounting. A and M are
not represented. The service, simulator, contracts, and oracle are
project-authored. Initial information is not matched to the full 12-workflow
protocol, study budgets remain unset, and no independent reviewer has assessed
the 60 workflow-by-arm cells. `PARITY-01` therefore remains 0/12.
