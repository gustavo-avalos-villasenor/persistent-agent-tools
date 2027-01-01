# Phase 4 generic plan runtime

The runtime implements versioned JSON plans with declared input types, typed local state, result slots, a closed instruction set, and a host-supplied capability policy. It uses Python's standard library. All examples are public synthetic interpreter conformance fixtures authored alongside the implementation. This is a self-reviewed engineering delivery and remains pending independent review.

## Files

- [ir_schema.json](ir_schema.json) is the exported JSON Schema. The interpreter uses the same grammar internally and validates its own schema subset. Operation IDs and signature types are supplied separately by the trusted host, so schema validation and capability admission together determine whether a plan can run.
- [interpreter.py](interpreter.py) contains the strict decoder, preflight, and execution entry point. Call `execute(plan, inputs, task_id=..., contract_id=..., operations=..., client=...)` with decoded data and a trusted policy mapping operation IDs to argument names and IR types. The client implements `call(operation, args) -> ClientResult`. Initialize state explicitly, bind a typed result in a branch, then choose the success or error block.
- [primitive_registry.json](primitive_registry.json) defines names, types, and semantics. [security_review.md](security_review.md) records threat boundaries and the line-referenced self-review.
- [conformance/run.py](conformance/run.py) checks outcomes and full request traces against [archive](conformance/archive.json), [weather](conformance/weather.json), and [workshop](conformance/workshop.json) fixtures and generated variants. The runner exits nonzero on a mismatch and checks schema and registry consistency.

## Acceptance and redesign checklist

| Requirement | Evidence and status |
| --- | --- |
| Versioned JSON AST, exact task and observed contract IDs, typed inputs, closed forms | [Schema](ir_schema.json) and [admission](interpreter.py#L529). The host separately supplies IDs and a typed operation policy. |
| Reject unknown instructions, fields, types, references, and operation IDs before dispatch | [Closed validation](interpreter.py#L203) and [whole-plan preflight](interpreter.py#L307). The runner checks zero calls even for an unknown operation nested in an unselected error branch. Statically incompatible operands are rejected during admission. Types of dynamic results are checked at use. |
| Typed constants, input/state reads and writes, allowlisted operation and typed argument binding | [Registry](primitive_registry.json), [call path](interpreter.py#L453), and the [archive plan](conformance/archive.json). Arguments derive from declared input and cursor state. |
| Post-test loop, null initial cursor, opaque continuation, explicit cycle history, and terminal null | [Archive plan](conformance/archive.json) and [loop implementation](interpreter.py#L519). Trace checks include an empty string cursor and an empty tenth terminal page. The cycle check fails on a repeated empty string cursor. |
| Candidate-chosen pointers and strict missing/type handling | [Lookup](interpreter.py#L245). The archive variants test malformed syntax, missing path, and an incompatible value. The workshop fixture tests escaped object keys and array access with strict indexing. |
| Explicit list construction, append, extend, membership, projection, stable sort and counts | [Registry](primitive_registry.json), [archive](conformance/archive.json), and [workshop](conformance/workshop.json). The runner checks Unicode ordering, stable ties, typed multikey ordering, and boolean/integer distinction. |
| Explicit null/equality, typed branching, bounded increment, failure and output construction | [Archive](conformance/archive.json) constructs its own keys and uses typed cursor/response handling. [Weather](conformance/weather.json) chooses a failure code based on the typed client error. Projection and sort raise stable runtime errors for missing or mistyped fields. |
| Budget enforcement and no partial success on fixture failures | [Budget and execution](interpreter.py#L411), [runner](conformance/run.py). The run checks a lower step limit, the default global step cap, loop exhaustion, successful terminal call ten, denial of call eleven, and an attempt to emit after that denial. Errors after accumulation yield only a code and counters. |
| Generic runtime with no workflow logic or untrusted side effect paths | [Security review](security_review.md) and [dispatch](interpreter.py#L453). Runtime identity is only a compatibility check. All three workflows use the unchanged interpreter and scripted capability interface. |
| Stale v1 rejected under v2, path-only repair preserving behavior | [Runner](conformance/run.py#L99) changes the toy archive contract identifier and two extraction pointers and supplies a changed envelope. Stale rejection uses zero calls. The repaired plan has the same successful output and full request trace. A host falsely reporting the old version still gets a missing-pointer failure in this case. Structural repair preservation is an evaluator obligation for future artifacts. |
| Reproducible engineering checks with fixture and runtime hashes | Exact command and stdout below. No v10 workflow candidate or private material appears in the suite. |
| Independent review before authoring | Pending. The line-referenced security review is the implementer's self-review. |
| Freeze public task, interpreter, schema, primitive registry, API policy, and evaluation protocol before authoring | Pending controller gate. The hashes below identify the checked implementation and the toy fixture policies. No v10 public release or evaluation freeze occurred. |
| Custodian-only fixture generation and oracle, isolated author workspace, staged candidate freezes and separate output/failure derivation before unsealing | Pending controller and reviewer gates. These are outside this worker task and have no conformance substitute. |

## Limitations

The language checks structure and statically incompatible types before dispatch. It relies on runtime checks for values whose shape is dynamic, and it does not prove that an arbitrary accepted plan reaches emission, follows each cursor, or selects the correct fields. A plan author must specify those behaviors. The runtime has no workflow-specific semantic validator, transport adapter, timeout, retry policy, or process isolation. The host must manage those boundaries. Only the toy envelope migration executed here. The result establishes neither independent authoring nor candidate performance, study-arm outcomes, parity, cost, or repair effectiveness.

## Reproduction

From the project directory, run:

```sh
python3 -B research/pilot/candidate_authoring_review/v10_heldout_pagination/runtime/conformance/run.py
```

Observed stdout (exit status 0):

```text
sha256 92b2693e6f8c78f12fc1520393eaa412d10b159c7d633e1229f26436b3a83515 conformance/archive.json
sha256 253333f1886da121ea6c71ccbadb607812bf05fd01984e2ba1eb2d89825e5b4d conformance/run.py
sha256 3e1b86508cc60a54ab1507361215e055c5fdbfc727b77f5c2080f7a554dbd55b conformance/weather.json
sha256 33f41550e45af92c9dddbc8fe7ec42a16e419ed66fb81257973ea083c9479e45 conformance/workshop.json
sha256 2b191a37228f10571f19f22d7dbd1226f35e0049a2735f73958a653519645332 interpreter.py
sha256 805b4aa6053d039df1ee22c1b5410cc2552ff2e9478fe2314a984f008a13ce42 ir_schema.json
sha256 b91c1a46a562ecfbe720f217c754b5395f67d5af2780ce60a39021bfb39c8bf7 primitive_registry.json
PASS archive: 2 calls, 69 steps, success
PASS weather: 1 calls, 8 steps, STATION_OFFLINE
PASS workshop: 1 calls, 17 steps, success
PASS stale contract: 0 calls, 0 steps, IDENTITY_MISMATCH
PASS changed envelope: 2 calls, 69 steps, success
PASS old pointers against changed envelope: 1 calls, 11 steps, MALFORMED_PAGE
PASS unknown operation: 0 calls, 0 steps, UNKNOWN_OPERATION
PASS unknown instruction: 0 calls, 0 steps, INVALID_PLAN
PASS unknown expression: 0 calls, 0 steps, INVALID_PLAN
PASS unknown field: 0 calls, 0 steps, INVALID_PLAN
PASS malformed pointer: 0 calls, 0 steps, INVALID_PLAN
PASS unknown type: 0 calls, 0 steps, INVALID_PLAN
PASS incompatible operand: 0 calls, 0 steps, INVALID_TYPES
PASS incompatible argument: 0 calls, 0 steps, INVALID_ARGUMENTS
PASS unknown operation in error branch: 0 calls, 0 steps, UNKNOWN_OPERATION
PASS unexpected capability argument: 0 calls, 0 steps, INVALID_ARGUMENTS
PASS noncanonical array index: 1 calls, 6 steps, MALFORMED_BIN
PASS out of range array index: 1 calls, 6 steps, MALFORMED_BIN
PASS wrong input type: 0 calls, 0 steps, INVALID_INPUTS
PASS repeated cursor: 2 calls, 53 steps, CURSOR_CYCLE
PASS wrong cursor type: 2 calls, 46 steps, MALFORMED_PAGE
PASS typed error after accumulation: 2 calls, 44 steps, ARCHIVE_ERROR
PASS client exception after accumulation: 2 calls, 44 steps, ARCHIVE_ERROR
PASS step budget: 1 calls, 10 steps, STEP_BUDGET
PASS default global step cap: 0 calls, 10000 steps, STEP_BUDGET
PASS loop budget: 1 calls, 34 steps, LOOP_LIMIT
PASS terminal at tenth call: 10 calls, 325 steps, success
PASS hard API cap and typed branch: 10 calls, 329 steps, REQUEST_LIMIT
PASS budget cannot emit success: 10 calls, 325 steps, API_BUDGET
PASS decoder duplicate key
PASS decoder nonfinite
PASS decoder float
PASS decoder invalid UTF-8
33 interpreter conformance checks passed
```

A separate runner check in a temporary copy changed the archive's expected total to 999. The runner exited 1 with an AssertionError.

No v10 authoring or evaluation, participant activity, manuscript change, schedule change, or phase advancement occurred.
