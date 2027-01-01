# Public API contract v2: CRM paginated directory read

This contract is revealed only after the v1 candidate and author report have
been frozen. The request method, endpoint, parameters, record fields, ordering,
and workflow goal are unchanged from v1. The successful response envelope has
changed to:

```json
{
  "data": {
    "results": [
      {
        "customer_id": "opaque string",
        "name": "string",
        "email": "string",
        "status": "active or inactive"
      }
    ]
  },
  "pagination": {
    "continuation": "opaque string or null"
  }
}
```

The record and continuation semantics remain those specified in
`public_contract_v1.md`. Candidate repair must change the response-path
mapping while preserving the same loop, projection, ordering, bounds, and
failure behavior. The old v1 candidate must fail closed when evaluated against
the v2 contract; it must not infer or silently accept the new envelope.

This one-envelope mutation is synthetic and does not imply that real APIs
change in this way or at this rate.
