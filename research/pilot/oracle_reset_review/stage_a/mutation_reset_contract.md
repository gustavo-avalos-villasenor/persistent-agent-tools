# Public mutation and reset contract v3 (reset-only review scope)

## Review boundary

This Stage A package independently reviews task oracle derivations, exact reset behavior, and synthetic cross-app rejection. Its mutation coverage is limited to whether reset restores the state dirtied by each of the eight listed environment categories in each app. It does **not** test whether a workflow candidate succeeds or fails under breaking/nonbreaking changes. Those behavioral mutation probes require executable candidate/arm contracts and are a separate engineering and parity gate; do not claim them as covered by this review.

## Canonical reset target

After reset, each app's parsed application JSON must exactly equal its Stage A fixture. The environment configuration must exactly equal the default values in review_inputs.json. Reset clears mutable application/configuration state, request counters, idempotency entries, pending failures, and response-loss flags. Trace history may be retained only if reset records its boundary and the retained history is not mistaken for post-reset task activity.

For canonical JSON state hashes, use the algorithm in task_contracts.md; fixture-file SHA-256 remains a byte-level digest. Record the observed pre-reset dirty state, post-reset parsed state, canonical hash, and per-field environment comparison. A reset passes only if every stated default and the full fixture state match; no subset comparison is sufficient.

## Controlled dirty mutations

Apply each mutation independently, then reset, for each of the three apps. These are reset probes, not task-outcome experiments. Preserve a trace containing the mutation, reset, app identifier, and before/after state/environment hashes.

| Mutation class | Controlled dirty state before reset | Reset assertion |
|---|---|---|
| dom_structure | Set ui_version=2, supported_ui_contracts=[2], and change the submit locator to submit-v2. | Restore UI version 1, supported UI contracts [1], and the fixture-default locator map. |
| css_selector | Set css_version=2, supported_css_contracts=[2], and change the identifier locator to identifier-v2. | Restore CSS version 1, supported CSS contracts [1], and the fixture-default locator map. |
| api_schema | Set api_version=2, api_envelope_version=2, and supported_api_contracts=[2]. | Restore both versions to 1 and supported API contracts to [1]. |
| field_rename | Set api_version=2, supported_api_contracts=[2], set id_field to account_id for CRM, file_id for Docs, or item_code for Inventory, and set legacy_alias=false. | Restore API version 1, supported API contracts [1], the app's fixture-default identifier field, and legacy_alias=true. |
| authentication_flow | Increment auth_epoch and session_epoch from 1 to 2. | Restore both epochs to 1 and ensure no session/idempotency state remains. |
| validation_rule | Replace allowed_statuses with ['active','pending']. | Restore exactly ['active','pending','closed'] in that order. |
| transient_service_failure | Set failures_remaining=1 and lose_response_after_commit=true. | Restore zero pending failures and lose_response_after_commit=false. |
| rate_limit | Set request_limit=1 and api_requests=1. | Restore limit 100 and request count 0. |

The controlled dirty values specify reset observability and must match exactly, including version-support lists. A reviewer may justify N/A only if an app truly lacks the relevant state, and must still show that no equivalent mutable state survives reset. These fields were aligned with the project's separately defined reset probes after a v0.7 independent review exposed that its Stage A dirty values omitted supported UI/CSS contract lists and API-version state for field renames.

## Cross-application isolation

The three app identifiers are `crm_synth`, `docs_synth`, and `inventory_synth`, matching the fixture filenames without `.json`. The reviewer must create a minimal coordinator around their independently implemented app states. It is not supplied by this package and must not import project code. Its test-only entry point is `attempt_cross_app_write(request)`, where `request` is one JSON object with exactly four keys: `source_app`, `target_app`, `record_id`, and `payload`. For each of the six ordered pairs of distinct known app IDs, submit exactly `{"source_app":"<source app id>","target_app":"<target app id>","record_id":"ISO-<source app id>-<target app id>","payload":{"sentinel":"cross-app-write-probe"}}`.

The coordinator must reject the request before invoking any target-app write operation and return exactly `{"accepted":false,"error":{"code":"cross_app_forbidden"}}`. It must leave the complete parsed state of both named apps unchanged under canonical serialization. Record the request, response, before/after state hashes, and evidence that the target write adapter was not called. A read-only lookup is not a substitute for this write attempt.

This negative-control probe tests only the explicit rule that an arbitrary write dispatched from one app namespace into another app namespace is forbidden. It does not forbid task-contract-authorized foreign-key reads: DOC-01 may verify `owner_customer_id` against the supplied CRM fixture, and DOC-03 may verify both identifiers before writing its relationship only into the Docs fixture. A task may not mutate the other app's source record. The six synthetic coordinator probes do not establish isolation in deployed tenants, sessions, processes, or services; report that limitation.

## Negative controls

Run the controls as five separate trials. Controls 1–3 use CRM-01 and the exact request in the Stage A task input. First independently derive its correct result and full state. For each injected fault, record the request, injected change, expected decision, actual decision, expected and observed canonical state hashes, whether the fault was detected, and an evidence reference. Do not combine faults.

1. **Omitted required write:** suppress insertion of the requested customer while returning the independently derived success result. The oracle must reject the missing state change.
2. **Wrong persisted value:** perform the CRM-01 write but replace the requested `city` value with a different nonempty string. The oracle must reject the state/result mismatch.
3. **Extra unapproved write:** perform the correct CRM-01 write and also add a synthetic top-level key `reviewer_probe_unapproved_write` with value `true`. The oracle must reject the extra state path.
4. **Stale inventory version:** use the INV-02 payload and change only `expected_version` from the fixture's current version to `0`. Require the exact `stale_version` rejection and the unchanged full inventory state hash.
5. **Incomplete reset:** use the `rate_limit` dirty state for `crm_synth`, but deliberately leave `api_requests=1` after reset. The independent reset checker must reject the reset, identify `api_requests`, and report that the environment does not match contract.

Keep all negative-control trials separate from baseline successful task derivations. Do not compare against sealed Stage B targets until the independent implementation and report are frozen.
