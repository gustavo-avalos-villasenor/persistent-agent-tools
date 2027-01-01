# Public task contracts v1

These contracts define operation semantics but disclose no expected result object, changed path, or final-state hash. Derive those independently from the contracts, payloads, and fixtures. A task succeeds only when its operation returns the specified result and the resulting application state satisfies the stated changes and preservation rules. Do not infer success merely from a successful response.

## Common result and state rules

- Each task's full returned result is the operation-specific JSON object defined in its row below; there is no additional shared result envelope. Rejected operations return no successful result and are reported with the stable error code defined below. They perform no application-state write.
- JSON object keys in result values are exactly the fields specified below; no extra fields. Arrays are ordered lexicographically by the record identifier unless the contract explicitly specifies input order.
- Strings used for identifiers are case-sensitive. Text values are Unicode NFC. Emails are trimmed and lowercased. Status and classification values are trimmed and lowercased. Other supplied text is trimmed but its letter case is preserved.
- A record create rejects an identifier already present (duplicate_identifier) and rejects missing, extra, or wrongly typed fields (invalid_payload). Updates reject unknown identifiers (not_found) and invalid fields (invalid_payload).
- Any customer or document reference that does not exist is rejected with not_found. Customer status must be one of the fixture's allowed statuses. Classification must be a nonempty string. Inventory quantity must be a nonnegative integer; booleans are rejected even though some languages treat them as integers.
- A failed operation leaves the entire application JSON state unchanged. A read-only operation never mutates application state.
- State paths in the reviewer report use RFC 6901 JSON Pointer. State comparison is over the whole parsed application JSON, including preservation of unrelated records and fields.
- Canonical state SHA-256 is computed over UTF-8 bytes of JSON serialized using Python standard-library JSON semantics with sort_keys=True, separators=(',', ':'), ensure_ascii=True, and allow_nan=False; arrays retain order and no trailing newline is included. This exact ASCII-escaped serialization rule is intentional for compatibility with the existing state-oracle implementation. It is distinct from the byte-level SHA-256 of a fixture file.

## CRM tasks

| ID | Contract |
|---|---|
| CRM-01 | Create exactly one customer using all five supplied fields: customer_id, name, email, city, status. Return exactly {"created":<created-customer-object>}; the object has exactly those five fields. Do not add defaults. |
| CRM-02 | Update only the supplied city for the identified customer. Preserve every other field and every other customer. Return exactly {"before":<complete-prior-customer-object>,"after":<complete-updated-customer-object>}. |
| CRM-03 | Select customers whose normalized status equals the requested status. Project exactly customer_id, name, email, city, and status; apply the common normalization rules; order by customer_id. Return exactly {"rows":[<projected-customer-objects>],"normalized":true}. |
| CRM-04 | Validate the entire records array before writing. The batch is atomic: if any identifier exists already or occurs more than once in the batch, reject the whole operation with duplicate_identifier; if any record violates CRM-01 field rules, reject with invalid_payload. Otherwise create all records in input order. Return exactly {"created":[<created-customer-objects>]} in input order. |

## DOC tasks

| ID | Contract |
|---|---|
| DOC-01 | Submit one document using document_id, owner_customer_id, and classification. The referenced owner must exist in the supplied CRM fixture. Set the submitted document's status to "submitted" and audit_seq to 1. Return exactly {"submitted":<complete-created-document-object>}. |
| DOC-02 | Update only the identified document's classification. This is an audited update: increment audit_seq by exactly one and preserve all other fields. Return exactly {"updated":<complete-updated-document-object>}. |
| DOC-03 | Confirm that the document and customer identifiers exist in their respective supplied fixtures. Store a relationship in the Docs fixture's links mapping from the document identifier to the customer identifier; do not modify either source record. Repeating the same link is idempotent; a conflicting existing link is rejected with link_conflict. Return exactly {"link":{"document_id":"<ID>","customer_id":"<ID>"}}. |
| DOC-04 | Select documents whose normalized status equals the requested status. Project exactly document_id, owner_customer_id, classification, status, and audit_seq; order by document_id. Return exactly {"rows":[<projected-document-objects>],"normalized":true}. |

## Inventory tasks

| ID | Contract |
|---|---|
| INV-01 | Create one item using sku, name, and quantity. SKU must be a nonempty string, name a nonempty string, and quantity a nonnegative integer (booleans are not integers for this rule). New items start at version=1. Return exactly {"created":<complete-created-item-object>}. |
| INV-02 | Compare expected_version with the stored item version before writing. If they differ, reject with stale_version and leave state unchanged. Otherwise set quantity to the requested nonnegative integer, increment version exactly once, preserve other item fields, and return exactly {"before":<complete-prior-item-object>,"after":<complete-updated-item-object>}. |
| INV-03 | Confirm both order and SKU exist. Store a relationship in the Inventory fixture's links mapping from order_id to sku; do not modify either source record. Repeating the same link is idempotent; a conflicting existing link is rejected with link_conflict. Return exactly {"link":{"order_id":"<ID>","sku":"<SKU>"}}. |
| INV-04 | Validate all updates before writing. The batch is atomic; each SKU may occur at most once, every target must exist, and each quantity must be a nonnegative integer. Duplicate SKUs reject the batch with duplicate_identifier; unknown targets reject with not_found; invalid quantities reject with invalid_payload. On success set each requested quantity and increment each corresponding version exactly once. Return exactly {"updated_skus":[<SKU identifiers>]} in input order. |

These contracts are a versioned specification for independent derivation. If an existing sealed target conflicts with them, record the discrepancy; do not silently change either the contract or the target during review.
