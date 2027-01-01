# Public v10 in-memory client checks

This Phase 4 engineering directory implements the [public domain draft](../public_domain_and_client_draft.md) and exercises the boundary relevant to the [acceptance draft](../evaluation_acceptance_draft.md). The current public contracts and interpreter are unchanged.

- [client.py](client.py) validates raw tool input before initializing the reply script. Its `inputs` property supplies a copy of the validated input for a future host call to the runtime. `capability_policy()` supplies only the CRM list signature. The host binds the observed contract separately. The client validates the exact request bindings and checks the stage-specific envelope and records for each accepted invocation. Malformed replies, out-of-domain bodies, and scripted errors produce distinct typed results.
- [public_fixtures.py](public_fixtures.py) defines deterministic synthetic replies. Each maximum-size case has 1,000 distinct records. There are 500 identifiers, each shared by a pair with different names and emails on different pages. Fixture row identity and the sort key are separate. The checks require both members of each pair to survive in original delivery order after stable sorting.
- [check.py](check.py) supplies the public fixture's predefined arguments, checks every response and trace, and exercises the existing generic runtime value, projection, and sorting functions outside the client. This verifies value bounds and ordering behavior without constructing or executing an IR plan.

Replies advance in script order after valid bindings. Rejected requests do not consume a reply. The client returns each valid envelope unchanged and keeps no cursor history. Its trace logs every invocation, including rejections, with its ordinal, operation, exact bounded JSON arguments, result tag, error code, and zero transport attempts. Traces are returned as copies. Direct Python calls outside the runtime's bounded JSON interface are rejected and logged with null snapshots if unrecordable. Scripts and traces are for public synthetic data. Script exhaustion is a harness diagnostic, and the scripted timeout involves no sleep or deadline.

The client checks single pages and records invocations. It has no transport, retries, traversal, projection, sorting, or enforcement of candidate stop conditions. The runtime's API cap and the evaluator's terminal, cycle, and post-error rules remain distinct. The runner deliberately issues additional direct calls to probe boundary behavior. Those calls provide neither candidate traversal evidence nor evidence about the ten-call interpreter cap. The per-call transport deadline and supervisor deadline remain outside this in-memory implementation.

## Reproduce

From the project root:

```sh
python3 -B research/pilot/candidate_authoring_review/v10_heldout_pagination/public_client/check.py
```

Add `--trace` to print every checked trace as JSON records after the summary. The runner exits nonzero on a mismatch. Observed exit status 0 and summary:

```text
sha256 2b191a37228f10571f19f22d7dbd1226f35e0049a2735f73958a653519645332 interpreter.py
sha256 3305ad080bc099cf8830bb62d6babae53e0033dc2fa2256f4fc40dc11e121d6c client.py
sha256 8167c357badb081e247b6bf5ab5469f62373418d4e963427bfb35a97b8a71d6c public_fixtures.py
sha256 0c549667806f6d500b4faf858a41e2ec649c48c86d65749921155c93f9293a81 check.py
PASS entry point: 15 invalid inputs rejected, valid lower bound accepted
PASS crm-customers-list-v1 maximum: 10 invocations, 0 transport, 1000 records, 500 cross-page ID ties, 226000/212029 raw/output chars, largest page 237196 bytes, output sha256 41fee1a68699ce13764155a452715abbf784db19bc5cd46e0c7055dbc73f78aa
PASS crm-customers-list-v1 responses: 15 malformed, 3 out of domain, exact byte cap accepted, empty and repeated tokens preserved, empty terminal accepted
PASS crm-customers-list-v2 maximum: 10 invocations, 0 transport, 1000 records, 500 cross-page ID ties, 226000/212029 raw/output chars, largest page 237223 bytes, output sha256 41fee1a68699ce13764155a452715abbf784db19bc5cd46e0c7055dbc73f78aa
PASS crm-customers-list-v2 responses: 15 malformed, 3 out of domain, exact byte cap accepted, empty and repeated tokens preserved, empty terminal accepted
PASS request guards: 11 invalid invocations, 3 scripted errors, 1 script-exhaustion diagnostic, trace snapshots isolated
PASS 43 trace groups, 79 exact invocations, 0 transport attempts
```

The trace export was decoded separately and contained all 43 trace groups and 79 invocation rows. Keep these checks and the archive worked example outside the proposed author release. These are public client and runtime primitive checks. No candidate, held-out fixtures, freeze, manuscript edit, or study occurred.
