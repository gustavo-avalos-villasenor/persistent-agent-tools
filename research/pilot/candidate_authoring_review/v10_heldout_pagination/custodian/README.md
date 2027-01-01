# v10 synthetic custodian runner

Phase 4 engineering draft based on the [acceptance criteria](../evaluation_acceptance_draft.md), [public domain and client specification](../public_domain_and_client_draft.md), and [in-memory capability](../public_client/README.md). The files in this directory belong on the custodian side. The public toy checks are review evidence and are outside the proposed author materials.

## Inputs and run

For a future authorized run, supply three files and a new output filename:

```sh
python3 -B research/pilot/candidate_authoring_review/v10_heldout_pagination/custodian/runner.py \
  --manifest /path/to/assignments.json --v1 /path/to/baseline.json \
  --v2 /path/to/repair.json --output /path/to/new-ledger.json
```

The manifest is strict UTF-8 JSON with exactly `run_id` (nonempty string), `cases` (nonempty ordered array), and `repair_lookup_locations` (array of distinct lookup-instruction addresses such as `/body/0/body/2`). Use a new run ID and output path for any fixture correction. The CLI rejects a document it cannot read or interpret as a manifest before assigning cases. It retains every array entry in a readable manifest, including malformed entries and every occurrence of a duplicate case ID.

Each logical case has exactly:

| Field | Meaning |
| --- | --- |
| `case_id` | Unique, nonempty Unicode string of at most 64 scalar values. |
| `scenario` | `success`, `cycle`, `response_error`, `client_error`, or `request_limit`. |
| `inputs` | Exact tool input with `status` and `page_size` under the public domain. |
| `pages` | One to ten logical replies in order, ending at the declared success or failure. |

A valid reply has exactly `records` and `next_cursor`. Each logical record contains the four public fields and a nonempty `row_id` of at most 64 Unicode scalar values, unique across the case. Row identity is stripped from wire data. Two records may share a customer ID and both must survive in stable delivery order among ties. Empty strings and null are separate cursor values. The derivation rejects extra replies after a stopping point and a missing stop at the declared scenario.

A designated fault replaces a reply with an object containing only `fault`. The supported response faults are `missing_status`, `wrong_status`, `invalid_json`, and `long_field`. The supported service faults are `timeout`, `transport_error`, and `http_error`, delivered as scripted error codes without transport. The logical stopping point rejects any declared scenario that disagrees with the actual sequence. Later extensions should specify additional combined-fault rules before assignment.

## Derivation, execution, and scoring

[oracle.py](oracle.py) derives the expected output, stable sort, failure code, and full request trace directly from logical records and continuations using Python data operations. It imports no client or runtime and reads no plan or observed output. Independence here describes the implementation and data flow. Independent human or second-agent review is pending.

[runner.py](runner.py) materializes v1 and v2 wire replies separately from the oracle and checks them through a fresh instance of the trusted client against the logical payload and expected trace before running a plan. A bad nominal value or wrong materialized payload is an invalid fixture. Designated malformed and out-of-domain replies proceed when the fixture precheck receives the intended client code.

Each logical assignment yields three rows. Baseline uses the supplied v1 plan under observed v1. Stale uses the same exact v1 bytes under observed v2 and requires `IDENTITY_MISMATCH` and zero invocations. Repair uses the supplied v2 plan against the same logical case under observed v2. A separate structural result requires the v1/v2 contract ID change and declared lookup edits from `/items` to `/data/results` and from `/next_cursor` to `/pagination/continuation`. It rejects changed control flow, data flow, error labels, or any other AST differences. Both path pairs must occur. Object key order and formatting are ignored. A structural failure is reported separately and cannot be offset by case scores.

Every finished run is scored with [score_case.py](../score_case.py), which compares exact typed output or failure code, exact ordered trace, and the runtime call count against the recorded trace length. The ledger retains separate mismatch flags, including when multiple flags occur on the same row.

| Execution status | Adjudication | Meaning |
| --- | --- | --- |
| `finished` | `candidate_pass` or `candidate_fail` | Scored against both expectations. Scripted timeouts belong here. |
| `not_run` | `invalid_fixture` | Logical or materialized fixture failed the precheck. Available precheck trace is separate from the evaluation trace. |
| `incomplete` | `unadjudicated` | Supervisor timeout, worker failure, or trusted harness error. A reason and available partial trace are retained. |

Counts report assigned, finished, adjudicated, passed, failed, incomplete, not run, invalid fixture, and unadjudicated by stage and scenario. Stale rejection has its own stage.

The worker runs as a child process with a default 30-second deadline from worker launch, including worker startup and plan decoding/admission. The parent fixture precheck is outside that deadline. It records completed client invocations as JSON lines. Timeout recovery retains the complete lines written before termination. An invocation interrupted before its line is written may be absent. This is process supervision for the in-memory client. It does not provision a sandbox, control arbitrary descendants, or implement network transport or transport deadlines.

## Digests and limitations

The ledger records SHA-256 of the original manifest and both artifact bytes. Each assignment includes canonical case, exact plan, runtime, policy, expectation, and script digests when available. The script digest covers an ordered list of hashes of wire reply bytes and literal scripted error codes. Canonical values use compact, key-sorted, ASCII-escaped JSON. Source hashes are taken before evaluation and checked again afterwards. Treat a report listing changed sources as unusable for claims. The CLI creates the ledger atomically without overwriting an existing path and prints the digest of the published bytes.

These identifiers support auditing and detect persistent source drift. They are not signatures, storage immutability, a freeze, or custody evidence, and cannot rule out transient modifications. Preserve source files, manifest and plan bytes separately in a future trusted custodian workspace. A parent process crash can prevent final publication. The draft has no resumable checkpoint ledger. There was no actual candidate run, full-scale plan or step-budget assessment, independent review, or study.

## Public toy verification

From the project root:

```sh
python3 -B research/pilot/candidate_authoring_review/v10_heldout_pagination/custodian/check.py
```

Observed exit status 0:

```text
PASS independent logical derivation and six structural comparison probes
PASS ledger: {'assigned': 42, 'finished': 38, 'adjudicated': 38, 'passed': 35, 'failed': 3, 'invalid_fixture': 3, 'incomplete': 1}
PASS fixture precheck detects payload drift
PASS real worker: stale rejection with zero calls; single-call trace persistence
PASS actual supervisor timeout, non-overwriting ledger, and CLI digest
```

The ledger totals come from injected toy observations and are scorer checks. The actual worker checks use only metadata and minimal opcode probes without a pagination workflow. The deadline probe uses a toy process that writes one trace entry and then sleeps. No hidden fixtures or candidate artifacts were generated or frozen.
