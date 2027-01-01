# Public API contract v1: CRM paginated directory read

This is the public interface description for the synthetic authoring exercise.
It contains no expected full-dataset output or evaluator seed.

## Operation

`GET /api/customers`

Query parameters:

- `status`: required exact status filter (`active` or `inactive`).
- `limit`: required integer from 1 through 100.
- `cursor`: optional opaque continuation token. Omit it on the first request.

Each successful response has this shape:

```json
{
  "items": [
    {
      "customer_id": "opaque string",
      "name": "string",
      "email": "string",
      "status": "active or inactive"
    }
  ],
  "next_cursor": "opaque string or null"
}
```

The service returns each matching record exactly once across the cursor chain.
Continuation values are opaque: clients must pass them back unchanged and
must not infer their meaning or calculate a next value. A null
`next_cursor` ends the chain. The service may return fewer records than
`limit` before the final page. A successful empty result has an empty `items`
array and a null `next_cursor`.

The same `status` and `limit` must be used on every request in one chain. A
repeated non-null cursor indicates a malformed chain and must fail closed.
Any non-success response aborts the operation; do not return partial results.
No write endpoint is part of this contract.

## Workflow goal

Build a deterministic read-only tool that accepts a status, follows every page
until the terminal cursor, projects each record to `customer_id`, `name`, and
`email`, sorts records by `customer_id` in ascending Unicode code-point order,
and returns exactly:

```json
{
  "records": [
    {"customer_id": "string", "name": "string", "email": "string"}
  ],
  "record_count": 0,
  "page_count": 0
}
```

`record_count` is the number of returned records; `page_count` is the number
of successful API responses consumed, including an empty response. The tool
must not assume a fixed dataset, record identifier, number of pages, cursor
value, or page length. The configured maximum is ten API requests per
invocation. A loop, malformed response, or exceeded request budget must yield
an explicit failure and no partial result.

The tool input object has exactly two fields: `status` (`active` or
`inactive`) and `page_size` (integer 1 through 100). `page_size` is passed as
the API's `limit` on every page request.

## Public author interface

The future candidate artifact must call an injected client method equivalent
to `get_customers(status, limit, cursor)`. It must not open sockets, access
files, read process environment, or issue requests to any other path. The
custodian will supply the client implementation and record every request.

The exact candidate-artifact schema and generic interpreter contract are not
yet frozen. Do not begin candidate authoring until those are separately
specified, hash-frozen, and present in the isolated author workspace.
