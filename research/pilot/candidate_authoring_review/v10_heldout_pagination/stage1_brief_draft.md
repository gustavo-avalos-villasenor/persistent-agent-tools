# Stage 1 author brief draft

Controller draft. Review and freeze this brief and the baseline-only release
before dispatch. The author receives the text below with the baseline task
contract, IR schema, and primitive registry.

## Assignment

Design a data-only ADAPT plan for task `CRM-PG-01` under observed contract
`crm-customers-list-v1`. Use IR version `adapt-plan/1`. Your only capability
is `crm.customers.list` with arguments `status: string`, `limit: integer`,
and `cursor: string_or_null`. The host validates the input's status and
page-size domains and validates each response envelope before handing it to
the plan. Inputs are exactly `status` (`active` or `inactive`) and
`page_size` (integer 1 through 100). Each page contains at most the requested
number of records. A valid record has the requested status and exactly the
documented fields. Customer IDs, names, emails, and non-null continuations
contain at most 64 Unicode scalar values. A successful client result
contains the original validated page.

Read the records array and continuation directly from the full page using
the documented JSON Pointers. Keep these references in lookup instructions,
so the response paths can be identified during review of the artifact.

The plan must follow opaque continuations through the terminal null,
preserving the task input bindings and respecting ten calls and 10,000
interpreter steps. An empty string can be a continuation. Short or empty
pages with a non-null continuation require another call. A terminal tenth
response can succeed. Count every successful page, including an empty
terminal page. Return precisely the projected records and the two counts
defined in the contract. Preserve delivery order among distinct records
with equal customer IDs.

Return `CRM_CURSOR_CYCLE` when a non-null continuation repeats,
`CRM_REQUEST_LIMIT` when the tenth valid response has a new non-null
continuation, `CRM_RESPONSE_ERROR` for client codes `MALFORMED_RESPONSE`
or `RESPONSE_OUT_OF_DOMAIN`, and `CRM_CLIENT_ERROR` for other client errors.
After any such failure, stop with no partial result. The evaluation checks
the exact request sequence as well as the outcome.

## Submit

Write `candidate.json` and `design.md` in the provided output directory.
The design note should describe your loop, continuation state, failure
handling, and output construction. Record available model identity, timing,
token counts, and material usage in `authorship.json`. Use JSON null for
unavailable values. The custodian records the frozen artifact digests.
