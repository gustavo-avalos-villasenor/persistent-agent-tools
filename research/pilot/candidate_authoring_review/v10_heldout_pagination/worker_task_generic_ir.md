# Worker task: implement and independently validate the generic plan runtime

**Status:** authoritative worker-task specification; delivery state is recorded in `PROGRESS.md`.
**Phase:** Phase 4 engineering only. This task cannot close Phase 4 or advance
Phases 5–6 by itself.

## Objective

Turn `generic_ir_redesign.md` into a small, task-independent, data-only plan
language and interpreter that can express the proposed read-only cursor
pagination workflow without embedding its CRM-specific pagination or output
logic in the runtime. Work only in a new implementation subdirectory under
this packet. Do not run an authoring/evaluation trial yet.

## Required deliverables

Create `runtime/` containing:

1. `ir_schema.json`: a closed, versioned JSON schema for the generic IR. Reject
   unknown instruction kinds, fields, types, and operation IDs before making
   any API call.
2. `interpreter.py`: deterministic interpreter for the accepted IR. It must
   enforce a global instruction budget and a hard maximum of ten API calls.
   API access must go through an injected capability client; candidate data
   must not choose URLs, headers, credentials, filesystem paths, shell
   commands, or arbitrary network destinations.
3. `primitive_registry.json`: exact primitive names, input/output types, and
   semantics. Keep primitives generic; do not add a CRM pagination helper,
   task-specific response parser, hidden filtering, or task-specific output
   builder.
4. `conformance/`: at least three unrelated toy plans that exercise the same
   generic primitives, including one bounded loop and one typed API error
   branch. Include expected results and a one-command runner. Label these as
   interpreter conformance checks, never candidate-performance evidence.
5. `security_review.md`: threat boundaries, rejected side-effect paths, budget
   behavior, malformed-input handling, and a line-referenced self-review.
6. `implementation_report.md`: design decisions, exact commands and outputs,
   limitations, file hashes, and a checklist mapping every requirement in
   `generic_ir_redesign.md` to implementation evidence.

## Acceptance criteria

- A candidate-authored plan can describe the API operation/arguments, cursor
  state, request loop, response extraction, accumulation, projection, sort,
  counts, output, and explicit failure behavior using only generic primitives.
- The interpreter does not infer cursor paths, page structure, filters,
  projected fields, sorting, or result shape from task identity.
- Malformed/unknown IR is rejected before the first client invocation.
- API errors are typed values; a plan can branch on them and fail without
  emitting partial success.
- Untrusted input cannot cause file, shell, environment, import, or network
  side effects outside the injected client. State the process-level isolation
  assumptions precisely; do not claim OS-enforced isolation unless actually
  implemented and evidenced.
- Three unrelated toy plans run through the same unchanged interpreter and
  capability-client interface. Include negative cases for unknown operation,
  malformed pointer, repeated cursor, exhausted budget, and API error.
- The conformance runner exits nonzero on any mismatch and records interpreter
  and fixture hashes. These checks are implementation evidence only, not a
  held-out benchmark.
- Do not create hidden fixtures, oracle, author workspace, or candidate output
  in this task. Those require a separately specified custodian/reviewer gate.
- Do not edit the manuscript to imply v10 was evaluated. Do not claim a phase
  gate passed. Update `PROGRESS.md` only after implementation is complete,
  with observed evidence and remaining gaps.

## Required report format

Finish with: (a) files created, (b) exact reproduction command and result,
(c) acceptance checklist with evidence paths, (d) unresolved risks, (e) a
clear statement that no v10 authoring/evaluation and no phase advancement
occurred. If a criterion cannot be met, explain why and do not silently
weaken it.

## Scope constraints

Use synthetic data only. No participant work, external service, real customer
data, credentials, production writes, cron, or systemd scheduling. Preserve
all superseded v10 drafts as historical artifacts. This implementation must
be independently reviewed before a blind authoring task is designed or
released.
