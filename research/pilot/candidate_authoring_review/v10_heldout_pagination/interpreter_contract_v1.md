# Generic pagination-plan interpreter contract v1

**Status:** superseded design draft; no interpreter code exists or has been
reviewed. Its pagination and output semantics are task-specific, which would
leave too little behavior for the candidate to design. Replace it with a
generic, task-independent plan interpreter before authoring; see
`reviewer_critique.md`.

## Candidate is data, never executable code

The candidate is one JSON object conforming to
`candidate_artifact_schema_v1.json`. The evaluator must reject extra keys,
unknown operations, unknown field bindings, malformed JSON Pointers, duplicate
projection fields, a request limit above ten, and any executable/source-code
field. No `eval`, dynamic imports, shell, filesystem, environment-variable, or
network access is available to the candidate.

The interpreter receives an injected `client` with one allowlisted method,
`get_customers(status, limit, cursor)`, and a validated task input containing
`status` and `page_size`. The method targets only the in-memory synthetic
fixture. It is not a general HTTP client.

## Execution semantics

1. Verify candidate `task_id`, contract identifier, exact schema version,
   client operation, and required input fields before any client call. On a
   contract mismatch, return `contract_mismatch_pre_dispatch` and record zero
   client calls.
2. Call the injected client using the bound status and page size. Pass
   `cursor=None` on the first request (the client omits the query parameter);
   on later requests pass the prior opaque cursor unchanged.
3. For every successful page, extract the records and next cursor using the
   candidate's JSON Pointers. Require a list of objects, required record
   fields, a string-or-null continuation, and no repeated non-null cursor.
4. Stop only when continuation is null. Fail without a partial result on a
   malformed page, client error, repeated cursor, or attempt to exceed the
   ten-call cap. Return a stable error code (`malformed_response`,
   `client_error`, `repeated_cursor`, or `request_limit_exceeded`) and no
   result field. Do not retry or issue a write. Preserve already observed
   pages only in the evaluator-owned diagnostic trace.
5. Project the allowlisted fields, sort by the declared string identifier in
   ascending Unicode code-point order, and construct the fixed output object
   exactly as specified in the public task brief. `page_count` includes every
   successfully consumed page, including an empty result page.
6. Record the ordered request parameters, returned contract ID, page count,
   termination reason, and result digest in an evaluator-owned trace. The
   candidate cannot write or forge trace fields.

## Version change

The runtime exposes a single observed contract ID for each run. Candidate
validation requires an exact match; it must not infer a new response envelope.
The v1 candidate is therefore rejected before the client is called under v2.
After the author freezes a v2 repair, the same generic interpreter must accept
it without source changes. The evaluator's independent contract observer, not
the candidate, supplies the observed contract ID.

## Required conformance cases before any author run

- Zero, one, and multiple pages, with page lengths varied independently of
  `page_size`.
- Active/inactive filtering, non-ASCII text, and identifiers whose sort order
  distinguishes code-point sorting from insertion order.
- A next cursor that is opaque and unrelated to a page number.
- Repeated cursor, malformed envelope, missing record field, client error,
  and ten-call exhaustion; each must fail with no partial output.
- v1 accepted under v1; v1 rejected before any call under v2; repaired v2
  accepted under v2 and rejected under v1 unless dual-version support is
  explicitly declared before authoring.

The conformance suite, fixture generator, oracle, and isolated runner must be
separately authored or independently reviewed before the candidate author sees
them. The current environment has not established this separation.
