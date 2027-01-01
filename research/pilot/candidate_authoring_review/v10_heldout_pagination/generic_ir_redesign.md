# Requirements for a compositional data-only IR

**Status:** reviewer requirements for redesign; no candidate or interpreter
implementation exists. This specification is intended to prevent the v10
exercise from collapsing into response-path copying.

## Evaluation target

The candidate must describe a new workflow that is not present in the current
v6 operation catalog. For the proposed paginated CRM directory task, the
candidate program must itself specify the request, control flow, response
extraction, accumulation, projection, ordering, and output construction. The
interpreter may provide generic operations but must not contain a
`paginate_customers`, CRM response parser, task-specific output builder, or
equivalent hidden shortcut.

This is a tool-plan authoring test. It still does not establish open-ended
source-code generation, general software repair, or a study-arm effect.

## Minimum candidate program structure

Use a JSON AST, not executable source. The candidate must declare:

- Exact task and observed API-contract identifiers.
- A typed mapping from task inputs to an allowlisted API operation's
  arguments.
- Persistent program state, including the current opaque cursor,
  accumulated records, and enough history to detect cursor cycles.
- A bounded post-test loop with explicit body and stop condition. The program
  must issue the first request with a null cursor, process its result, and
  stop only after observing the terminal null continuation.
- Response extraction using JSON Pointers chosen from the public contract.
- Accumulation, field projection, sorting, record/page counts, and final
  output construction as explicit candidate-authored data-flow steps.
- Failure branches for a repeated cursor, malformed response, client error,
  or exhausted request budget. A failure must not emit a partial success
  object.

The candidate schema must not hard-code the v1/v2 response pointers, field
projection, sort field, or output values. Those are authored from the task
brief and public contract, then checked against the frozen workflow contract.

## Minimum generic interpreter primitives

The interpreter may provide only task-independent operations:

1. Typed constants, input/state reads, and state writes.
2. One capability-checked API call instruction that names an allowlisted
   operation ID and binds typed arguments. The injected client controls the
   endpoint, method, identity, and permissions; candidate data cannot specify
   URLs, headers, credentials, or arbitrary network destinations. Return a
   typed success/error value rather than raising an uncatchable exception.
3. JSON Pointer lookup with strict missing/type-error behavior.
4. Bounded list construction, append/extend, membership, length, projection,
   and stable sorting over declared scalar keys.
5. Null/equality predicates, typed-result branching, and bounded
   `repeat-until` control flow.
6. Bounded integer increment, explicit failure with a stable error code, and
   result emission.

No primitive may implement CRM pagination, infer a cursor field, filter the
task's records, or construct the task's exact output. Reject unknown
instructions and keys before the first client call. Enforce a global step
budget and at most ten API calls, even if candidate-supplied bounds are larger.
Never use `eval`, dynamic imports, shell, filesystem, environment variables,
or arbitrary network access.

## Version-change requirement

The evaluator supplies the observed contract ID separately from the
candidate. A v1 artifact must reject under v2 before any client invocation.
The v2 repair may change the response extraction paths but must preserve its
control/data-flow behavior, projections, outputs, bounds, and failure rules.
The same interpreter binary must execute both versions without source edits.

## Evidence required before authoring

- Independently review the interpreter implementation to show no task-specific
  pagination/output shortcut and no path to arbitrary side effects.
- Test its primitives with several unrelated toy plans; these tests are
  interpreter conformance evidence, not v10 candidate performance.
- Freeze the v1 public task, interpreter source, IR schema, primitive registry,
  API capability policy, and evaluation protocol before authoring.
- Generate seeded fixture data and expected outputs in a custodian-only
  evaluator. The author workspace must not be able to read the generator,
  seeds, oracle, prior candidate catalog, or test results.
- Freeze Stage 1 candidate bytes before revealing v2. Freeze the repair before
  any candidate execution or oracle comparison.
- Have a separate reviewer derive the task outputs and failure semantics from
  the public specification before unsealing the custodian targets.

No such implementation, tests, isolation boundary, evaluator, or independent
review currently exists. Until they do, the existing v10 schemas and briefs
remain superseded design material only.
