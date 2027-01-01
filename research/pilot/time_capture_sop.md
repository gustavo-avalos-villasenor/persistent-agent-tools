# Human activity time-capture procedure

**Status:** instrument specification only. It has not been exercised with participants, and no participant collection is authorized by this document. Obtain the institution's determination for the exact activity before any human-participant dry-run or data collection.

## Attempt-scoped activity

Record one row per person, assigned attempt, activity code, and uninterrupted active-work segment. Link rows with the stable `attempt_id`; use a pseudonymous `participant_code`, role, and artifact version. Start the timer when the person begins work on the delivered task. Stop it when work pauses, the activity changes, or the person finishes. Begin another row on resumption or when the activity code changes. Do not combine overlapping work by different people: record each person's active minutes separately, so totals represent person-minutes.

For a given `participant_code`, recorded intervals must not overlap across attempts, roles, or activity codes. The log validator rejects overlapping UTC intervals; touching endpoints are allowed for adjacent segments. Resolve any overlap against the contemporaneous source and preserve a correction trail rather than deleting or silently adjusting either row.

Use UTC timestamps for `start_utc` and `stop_utc`. `active_minutes` is the timer-measured active interval, in decimal minutes. When `interruption_reason_code=none`, it must match timestamp elapsed time within three seconds. If work is interrupted, stop the segment at the interruption; record why that segment ended, and start a new segment when work resumes. Interruption codes are `participant_break`, `external_interruption`, `technical_interruption`, `supervisor_interruption`, or `other`. Use `none` for a segment ending without an interruption. `other` requires a short non-identifying explanation in `notes_redacted`.

This attempt-scoped file is for labor attributable to an assigned attempt, including operation, approval, diagnosis, recovery, and attempt-specific maintenance. Do not attach one-time tool construction or shared registry/setup work to an arbitrary attempt, and do not duplicate shared minutes across attempts.

## Shared lifecycle resources

Record construction, initial specification, shared validation, registry setup, and other work that supports multiple attempts in `lifecycle_resource_log_template.csv`. Use one row per resource event and a stable `scope_type`/`scope_id` such as `workflow_artifact`, `registry_release`, `change_event`, or `study_shared`; link `related_attempt_id` only when the event is truly attempt-specific. `resource_type` distinguishes human time, model/API spend, compute, infrastructure, and other direct resources. Preserve quantity/unit and any directly observed expenditure separately; do not convert person-minutes to wages in the raw log. Keep observed values distinct from scenario-derived values and link every row to evidence.

Each shared event must have an allocation rule before analysis. Count it once at its declared scope, then allocate it only within a declared workload scenario using a recorded eligible-use denominator or distribution. Never replicate the same construction event into every attempt row. If a defensible workload allocation is unavailable, report the shared cost separately and do not claim a pooled cost-per-success or break-even estimate. Wage conversion is a secondary analysis with a dated, cited rate source and sensitivity range.

## Activity codes and confirmation

Use the protocol's activity categories: specification, exploration, authoring, validation, review/approval, operation/monitoring, diagnosis, repair/rebuild, regression, rollback/recovery, and migration. Record all labor on failed or stopped attempts, including later diagnosis and recovery, against the same attempt when attributable to it. The `observer_or_logger` field identifies the pseudonymous observer or the validated timer/logger version. At the end of each segment, the participant confirms the recorded activity and minutes; record that in `participant_confirmed_boolean`. Resolve discrepancies before locking the record and preserve the correction trail in the study's controlled audit record. A `false` value is retained as an unresolved source record and must not pass analysis-ready validation until reconciled and confirmed; never silently change it to `true`.

## Missing or uncertain time

Never infer time from tokens, commits, machine latency, or recollection after the session. Preserve an incomplete source row, leave unknown timestamps/minutes blank, and flag it for adjudication; do not replace unknown time with zero or a midpoint. The analysis-ready log validator should fail until the missing field is resolved from an authorized contemporaneous source. If it cannot be resolved, retain the attempt in the intention-to-treat denominator, disclose missing labor, and report a prespecified missing-time sensitivity analysis. Do not exclude the task outcome because its time record is incomplete.

## Privacy and limits

Use pseudonymous IDs. Do not place names, email addresses, task free text, screenshots, or secrets in notes. Any screen/activity logger must be validated and included in the institutional review determination; a manual observer with a timer is the default instrument. Keep raw logs access-controlled. This procedure specifies the intended measurement; validator tests establish only structural and arithmetic consistency, not participant compliance or measurement validity.
