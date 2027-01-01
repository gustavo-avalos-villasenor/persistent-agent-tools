# Baseline customer-directory contract

The task is to read all customer records matching the supplied status.
The input has exactly two fields, `status` (`active` or `inactive`) and
`page_size` (integer 1 through 100).

Call `crm.customers.list` with `status`, `limit` equal to `page_size`,
and `cursor`. Use null for the initial call. A successful response is
an object with exactly `items` and `next_cursor`. `items` is an array
of at most `limit` objects, each with exactly `customer_id`, `name`,
`email`, and `status`. The first three fields are strings of at most
64 Unicode scalar values. The status equals the supplied status.
`next_cursor` is null or an opaque string of at most 64 Unicode scalar
values. The host validates these response properties.

Copy a non-null continuation unchanged into the next call. Pass the same
status and limit every time. Null ends the chain. A short page, including an
empty page, can have a continuation. An empty directory returns one empty
terminal page. The reply sequence delivers each matching synthetic record
once. Different records can have the same customer ID.

The output has exactly `records`, `record_count`, and `page_count`.
`records` contains the projection of each delivered record onto
`customer_id`, `name`, and `email`. Sort by ascending customer ID in
Unicode code-point order and preserve delivery order within ties.
`record_count` is the number of projected records. `page_count` is the
number of successful responses consumed, including an empty terminal page.
Preserve the delivered string values.

The brief defines the failure codes and call and step limits. Failure
returns only the explicit code, with no partial output.
