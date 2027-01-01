# Pagination evaluation acceptance criteria

Status: reviewer draft derived from the public contracts. Freeze the protocol
and evidence rules before candidate authoring. Keep concrete held-out fixtures,
seeds, and expected outputs in a separate custodian workspace.

| Observation | Required evidence |
|---|---|
| Complete traversal | Start with the injected client's null cursor, then request each opaque continuation exactly as returned. Keep status and page size constant. Stop after consuming the first terminal null response, including an empty response. A short page can still have a continuation. |
| Correct output | Compare the entire output with the custodian oracle. Verify the exact projected fields, Unicode code-point order, returned record count, and consumed successful page count. |
| Failure | Check repeated cursor, malformed response, client error, and nonterminal continuation at the request limit. Require an explicit failure and no partial result. Validate the call trace, including the absence of an eleventh call. A terminal tenth response is eligible for success. |
| Contract change | Under observed v2, the frozen v1 artifact must reject with zero client invocations. Evaluate the repaired artifact under v2 on the same logical data and failure scenarios. Compare plan structure excluding the contract ID and the declared response pointer changes. |

The injected client receives a null cursor on the initial call. An HTTP
adapter represents that value by omitting the optional cursor query parameter,
as specified in the public API contract.

## Review before freeze

- Reconcile the public input and response domains with the runtime bounds.
  Ten pages of up to 100 records fit the item-count limit, but valid strings
  and accumulated values can exceed the runtime's per-string and total text
  limits. Publish the supported domain before assignment and classify
  out-of-domain responses separately from valid candidate cases.
- Define which response properties the trusted adapter enforces and which
  the candidate must verify. In particular, specify handling for records
  whose status is absent or inconsistent with the request. Apply the same
  rule to baseline and changed envelopes.
- The public conformance archive plan already demonstrates the core cursor
  loop, cycle detection, accumulation, projection, and path-only migration.
  Keep its plan and conformance runner outside the author workspace for a
  composition claim. Disclose any exposure to that example. If supplied
  to the author, treat the task as adaptation from a worked example.
- Freeze the runtime with the capability policy and client resource
  boundary. The runtime's ten-call budget counts invocations of the
  injected client. If a transport is used, its retry behavior and
  deadlines must be fixed so the request trace has an unambiguous meaning.

Store the decision and call trace for each assigned case. A correct result
with an incorrect trace is a failure. An incomplete case stays in the ledger.
Interpreter conformance and candidate performance are reported separately.
This synthetic workflow does not establish comparative study-arm performance.

## Review of the public domain draft

The reproduced value-boundary check accepted the 1,000-record accumulation
and projected output at the proposed 64-scalar field limit in both envelope
versions. This verifies the JSON value envelope. Candidate execution still
has to finish within the step budget at that boundary. Retain a maximum
supported traversal as an evaluation requirement.

For the synthetic domain, use distinct records with the same customer ID as
an intentional ordering case. A fixture's internal row identity is separate
from its projected ID. Keep both records and preserve their delivery order
among equal keys. Confirm this rule in the author-facing contract before
freeze so both reviewers derive the same expected output.

Retain every assigned case in the ledger. Prespecify the difference between
a declared invalid-response scenario, a nominal case invalidated by a faulty
fixture, and an incomplete infrastructure run. Record the reason and
denominator for each category. A fixture correction creates a new versioned
run while preserving the original trace and adjudication.

### Ledger boundaries

Assign a case ID, intended scenario, and fixture digest before execution.
Record the plan, runtime, policy and case digests alongside the observed
contract, trace and outcome. Keep separate fields for execution status
(finished or incomplete) and adjudication (candidate pass, candidate fail,
invalid fixture, or unadjudicated). A planned timeout emitted by the client
is a finished case. A supervisor timeout is incomplete and retains the
partial trace. A stale-contract case with a client invocation fails even
if the plan eventually returns an error.

Report assigned, finished, adjudicated, and passed counts by stage and
scenario. For scoring, keep wrong outcomes and wrong traces as separate
diagnostic flags even when both occur in one failed case. On v2, report
the frozen v1 rejection check separately from the repaired candidate's
success and failure cases.

### Run-level interpretation

Report behavioral outcomes per case even when the v2 artifact changes
disallowed structure. Call the repair compliant only if structural
comparison passes, the planned v2 cases pass, and stale v1 rejection
under v2 is verified. Report invalid or incomplete cases separately
before making any aggregate claim about the assigned set.

Run hashes identify the bytes supplied to the evaluator. Before execution,
compare those hashes with the independently recorded stage freezes and
their ancestry. A digest calculated during evaluation does not prove
that the artifact was frozen before the next contract was revealed.

### Proposed failure labels for the public brief

Use public, task-specific labels for plan failures so the exact scorer
can distinguish a requested failure branch from an incidental runtime
fault. Freeze the same labels for both authoring stages.

| Scenario | Expected final code |
|---|---|
| A non-null continuation repeats | `CRM_CURSOR_CYCLE` |
| The client reports invalid or out-of-domain response data in a declared fault case | `CRM_RESPONSE_ERROR` |
| The client returns a scripted timeout or other service error | `CRM_CLIENT_ERROR` |
| The tenth valid response has a new non-null continuation | `CRM_REQUEST_LIMIT` |
| The runtime observes v2 with the frozen v1 candidate | `IDENTITY_MISMATCH` (runtime admission, zero calls) |

Design the primary scenarios with one designated fault each. If later
scenarios combine faults, publish a precedence rule before assigning
either stage. Expected labels do not replace trace checks. In the scripted
client, replies advance in script order once argument guards pass, so a
plausible output can be produced despite an incorrect cursor sequence.
