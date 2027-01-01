# Reviewer critique of the v10 held-out task draft

**Review status:** same-context design review; not independent evidence and not
an evaluation result.

## Main finding: candidate authorship is currently too thin

The v1/v2 JSON Schemas constrain `task_id`, operation ID, request bindings,
page limit, output projection, and sort field/order to constants. The only
material candidate choices left are the two response JSON Pointers and an ID.
The interpreter contract assigns the pagination loop, request budget,
repeated-cursor handling, error behavior, projection, sorting, and output
assembly to the generic runtime. Under these files, the author would mainly
copy `/items` and `/next_cursor` from the public contract, then change those
paths to `/data/results` and `/pagination/continuation` after drift.

That is a legitimate test of API-contract path mapping and a minimal schema
repair. It is not evidence that an AI designed a new deterministic tool,
composed a workflow, or authored pagination logic. Calling it a held-out
tool-synthesis evaluation would overstate what the candidate does.

## Required redesign before authoring

Keep the data-only safety boundary, but make the candidate a small executable
plan in a generic, task-independent IR. The IR should expose only audited
primitives (for example, typed API call, JSON extraction, bounded loop,
append, field projection, stable sort, count, and result emission). The
candidate should define the control/data flow that composes those primitives;
the interpreter must not contain CRM-PG-01-specific pagination, projection,
or output logic. Specify an exact schema and semantics, including type checks,
loop bounds, cursor cycle handling, error atomicity, and trace events.

Then freeze a new operation absent from the existing catalog and generate
fresh held-out fixtures whose data and expected outputs are inaccessible to
the authoring workspace. The v2 change should alter a public contract while
leaving task semantics fixed. Require the v1 candidate to fail before backend
dispatch under v2 and the v2 repair to pass exact-output, state/read-trace,
budget, and negative-case checks. Compare canonical candidate semantics with
v4/v5 and prior artifacts so changed IDs or path strings alone are not
counted as new tool behavior.

## Independence and readiness limits

The current A2A bridge runs on the host and serves HTTP 200, but the target
Codex conversation remains writer-locked by the managed app-server. The
authoring workspace is not OS-isolated from project/evaluator files. Therefore
no candidate authoring can begin yet. A separate reviewer must inspect the
frozen task and oracle before expected outputs are disclosed. No hidden
fixture, oracle, interpreter, candidate, or run currently exists.

Until the redesign and isolation requirements are met, retain this packet as
an unexecuted design draft. Do not update phase status, parity, or manuscript
results from it.
