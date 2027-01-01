# v10 CRM pagination domain and read-only client

Reviewer draft for Phase 4. The public rules below narrow the supported synthetic domain consistently across both envelope versions. They are proposed additions to the public contracts, not an approved release. The historical contracts and runtime are unchanged.

## Proposed public rules

### Tool input

The input is a JSON object containing exactly `status` and `page_size`. Status is the exact, case-sensitive string `active` or `inactive`. Page size is a JSON integer from 1 through 100 inclusive. Booleans, decimal literals such as `1.0`, stringified integers, extra fields, missing fields, and duplicate keys are invalid. The trusted entry point rejects invalid input before running the plan or invoking the client. The generic IR can declare the input types but does not enforce the status enum or page-size range.

### Successful response domain

Use the response envelope published for the observed contract. Every object in the envelope has exactly the documented keys. Each page has between zero and the requested limit records. Each record has exactly `customer_id`, `name`, `email`, and `status`. The first three are strings of **zero through 64 Unicode scalar values each**. Status is the requested status. No email syntax check, case folding, trimming, or Unicode normalization applies. Sort by customer ID in ascending Unicode code-point order, retaining response order among equal keys.

A continuation is null or an opaque string of zero through 64 Unicode scalar values. An empty string is a token and stays distinct from null. The client preserves strings exactly after decoding JSON escapes. Short or empty pages with a non-null continuation do not terminate traversal. A directory with no matching records returns an empty first page with null continuation. The first terminal null ends traversal and the successful terminal response counts as a page. A success can include up to ten pages and 1,000 records. An otherwise valid non-null continuation after call ten is a request-limit failure. Repeated continuation values are a workflow failure, even if each page separately satisfies the shape rules.

The length limit counts decoded scalar values and applies to each field independently. UTF-8 input must be valid, duplicate object keys are rejected, and strings must contain no lone surrogate code points. If an HTTP transport is used, the response body cap is 1,048,576 bytes, measured before JSON decoding. The transport requests identity encoding and rejects compressed responses. Valid canonical pages, including ASCII-escaped encodings of supplementary characters, fit this cap. Oversized wire representations may be outside the supported domain even when a short serialization of the same JSON value would fit.

### Injected capability

The host grants only `crm.customers.list` for task `CRM-PG-01` and supplies the observed contract ID for the current stage. The exact IR signature is `{"status":"string","limit":"integer","cursor":"string_or_null"}`. The client implements `call(operation, args) -> ClientResult`. It maps the operation to fixed `GET /api/customers` at the configured synthetic service or implements the same boundary entirely in memory. Host configuration owns the origin, endpoint, credentials if any, and read-only permissions. Plan data can supply only the typed query values. It cannot supply destinations, headers, credentials, methods, paths, or shell instructions.

The client checks operation, exact argument keys and types, authorized status, limit range, and cursor length and scalar validity before any transport attempt. It also checks that status equals the validated task input and limit equals its page size on every invocation. A rejection yields `ClientResult(False, "INVALID_REQUEST")` with zero transport attempts. The initial call passes cursor null. An HTTP adapter omits the query parameter for null, sends `cursor=` for the empty string, and query-encodes every other token as one parameter value. It does not interpret the token or follow it as a URL. The candidate remains responsible for the null-first sequence, preserving the status and limit bindings, relaying continuations, and detecting cycles. The evaluator checks those properties from the call trace.

The client validates the published envelope and all records for the observed version before returning `ClientResult(True, envelope)`. A missing, invalid, or mismatched record status fails the entire response with `MALFORMED_RESPONSE`. The same check applies to both versions. The client also rejects an unexpected key, missing field, wrong value type, page larger than the requested limit, or malformed JSON as `MALFORMED_RESPONSE`. Exceeding the supported text lengths or wire-body byte cap yields `RESPONSE_OUT_OF_DOMAIN`. The client passes a valid envelope through unchanged, in delivery order. It does not select a subset of records, normalize fields, combine pages, remember cursor history, project, sort, or build the tool output.

The candidate must explicitly select the success/error branch, choose response paths, manage state and traversal, and construct the result. It must stop on an error without returning accumulated records. If a trusted client flags malformed content, the candidate is evaluated on its error branch. A separate interpreter conformance probe can exercise path and type guards using a stub that bypasses client validation. Such a probe does not represent the trusted v10 capability.

### Retries, deadlines, and traces

Prefer a deterministic in-memory client for this synthetic exercise. Scripted timeout cases return `CLIENT_TIMEOUT` on the assigned invocation without sleeping. For any HTTP binding, permit at most **one transport attempt per client invocation**. Disable automatic retries, redirects, authentication replays, and speculative requests. The plan must abort after any client error, including temporary failures. No fallback read is permitted. Use a **2-second monotonic deadline per client invocation** from entry through connection, body read, decoding, and validation. If the deadline expires, return `CLIENT_TIMEOUT`, cancel or close the transport, and discard any late response. Other transport failures yield `TRANSPORT_ERROR`. HTTP status other than 200 yields `HTTP_ERROR`. Error results expose only stable codes. These are proposed client settings. The current interpreter has no timeouts or HTTP adapter.

The runtime counts up to ten client invocations even if they are rejected by argument guards, throw, or time out. Its own rejected call eleven makes no client invocation. Host policy retains the default 10,000 interpreter steps and ten client invocations. A proposed **30-second supervisor deadline** begins at per-case invocation, includes input and plan validation and execution, and applies to an isolated worker. A supervisor deadline is recorded as an incomplete infrastructure outcome, with any partial trace kept and no tool success. A scripted or client-enforced timeout delivered as a typed result is a workflow failure case. The supervisor is a separate mechanism for a blocked or failed client/worker and remains to be implemented.

Record invocation ordinal, operation, exact typed arguments, result tag and stable code, and whether transport started. If HTTP is used, also record the separate transport attempt ordinal and status or timeout. Redact credentials and raw internal exception details. A locally rejected invocation counts as one client invocation and zero transport attempts. In-memory cases have zero transport attempts. A candidate's success requires the exact expected result and complete expected invocation trace. Any request after a terminal page or client error is a trace failure even if the candidate eventually fails.

## Reviewer notes and evidence

### Bounds reconciliation

[The snapshot routine](runtime/interpreter.py#L126) counts every value and key as a node. Its text counter includes both object keys and string values, using decoded Python string length. Limits are 1,000 elements per container, 20,000 nodes, 8,192 characters per string, 262,144 total text characters, and depth 48 with the root at zero. The strict byte decoder has a separate 1 MiB cap. Snapshot checks apply individually to the response, accumulated list, constructed object, and emitted output. They are not an aggregate process memory limit.

| Largest supported value | Max list size | Max depth | Nodes | Text characters |
| --- | ---: | ---: | ---: | ---: |
| v1 page with 100 rows and a full non-null cursor | 100 | 3 | 905 | 22,680 |
| v2 page with 100 rows and a full non-null cursor | 100 | 4 | 909 | 22,697 |
| Raw accumulated records, 1,000 rows | 1,000 | 2 | 9,001 | 226,000 |
| Final object with 1,000 projected rows and both counts | 1,000 | 3 | 7,007 | 212,029 |

Each raw row contributes 26 key characters plus 192 projected-field characters plus eight for the longer status `inactive`. Each projected row contributes 20 key characters and 192 value characters. The output's three keys add 29 characters. The current limits therefore support raw accumulation followed by projection and emission at the maximum size. The draft does not require wrapping all ten response envelopes in one value or keeping both the raw and projected arrays in the same constructed object. Such plan-specific values are still subject to the runtime budgets. With the historical uncapped strings, even 77 characters per projected field would make a correctly shaped 1,000-row raw accumulation consume 265,000 characters and fail.

### Case attribution and release boundary

Keep deliberate malformed, repeated-cursor, client-error, and request-limit cases in their declared categories. An accidental out-of-domain response in a nominal valid task is a fixture/environment issue. Record it separately, retain its invocation trace, and do not score the candidate on that case as if a valid response had been supplied. A candidate that instead exceeds runtime limits with its own intermediate value on valid data has a candidate failure. The validator must distinguish wire or scalar caps from bad schema where possible. When an oversize wire body prevents decoding, the size classification takes precedence. The host must also distinguish a candidate's bad bindings from transport infrastructure failures.

Release only the agreed public input/domain and capability rules, stage-specific public contract, needed runtime/schema/registry material, and author instructions for that stage. The v2 envelope and identifier stay separate from Stage 1. Exclude the archive worked example, conformance runner and fixtures, reports and stdout containing example details, evaluation drafts, superseded fixed-workflow schemas, custodian materials, and repository history. Use a clean allowlist export rather than copying this directory. Disclose prior archive-example exposure. If the example is supplied, classify the exercise as adaptation from a worked example.

### Reproducible value-boundary check

The following check uses only public formulas and the current runtime's JSON boundary. It creates ephemeral in-memory values, executes no IR plan, and makes no client calls. Run from the project root.

```sh
python3 -B - <<'PY'
import json
import sys

sys.path.insert(0, "research/pilot/candidate_authoring_review/v10_heldout_pagination/runtime")
from interpreter import Fault, _copy_json, decode_json

def metrics(value, depth=0):
    children = []
    if type(value) is dict:
        children = [item for pair in value.items() for item in pair]
    elif type(value) is list:
        children = value
    parts = [metrics(child, depth + 1) for child in children]
    return (1 + sum(part[0] for part in parts),
            (len(value) if type(value) is str else 0) + sum(part[1] for part in parts),
            max([depth] + [part[2] for part in parts]))

token = "\U0001f680" * 64
rows = [dict(customer_id=token[:-1] + chr(0x10000 + i), name=token,
             email=token, status="inactive") for i in range(1000)]
raw = []
for offset in range(0, 1000, 100):
    raw = _copy_json(raw + rows[offset:offset + 100])
projected = [{key: item[key] for key in ("customer_id", "name", "email")} for item in raw]
values = {
    "v1": {"items": rows[:100], "next_cursor": token},
    "v2": {"data": {"results": rows[:100]}, "pagination": {"continuation": token}},
    "raw": raw,
    "output": dict(records=projected, record_count=1000, page_count=10),
}
for label, value in values.items():
    copied = _copy_json(value)
    assert copied == value
    print(label, "nodes/text/depth", *metrics(copied))
    if label in ("v1", "v2"):
        payload = json.dumps(value, ensure_ascii=True, separators=(",", ":")).encode("ascii")
        assert decode_json(payload) == value
        print(label, "ASCII-escaped wire bytes", len(payload))
long = "x" * 77
try:
    _copy_json([dict(customer_id=long, name=long, email=long, status="inactive")] * 1000)
except Fault as error:
    assert str(error) == "VALUE_LIMIT"
    print("77-character accumulated fields:", error)
else:
    raise AssertionError("oversized accumulation was accepted")
PY
```

Observed exit status 0 using interpreter SHA-256
`2b191a37228f10571f19f22d7dbd1226f35e0049a2735f73958a653519645332`.

```text
v1 nodes/text/depth 905 22680 3
v1 ASCII-escaped wire bytes 237196
v2 nodes/text/depth 909 22697 4
v2 ASCII-escaped wire bytes 237223
raw nodes/text/depth 9001 226000 2
output nodes/text/depth 7007 212029 3
77-character accumulated fields: VALUE_LIMIT
```

This check establishes value admission under the current runtime. It does not exercise plan execution, adapter validation, transport deadlines, or candidate correctness. The capability, runtime packaging, and disclosure rules remain subject to controller and independent review before any freeze.

