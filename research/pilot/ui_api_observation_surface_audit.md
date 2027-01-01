# UI/API observation-surface audit

**Date:** 2026-11-23
**Classification:** source-level feasibility audit; not an execution or parity result.

## Status update after JSON API v0.1 (2026-11-23)

The initial finding below that no JSON API existed was accurate when first written, but is now superseded in part. `local_pilot_api.py` and `public_api_contracts.json` add a loopback JSON contract and execution service for the two protocol tasks assigned to the API channel (CRM-04 and INV-04). The current HTTP surface is:

| Method/path | Behavior | Limits |
|---|---|---|
| `GET /api/v1/workflows` | Returns the versioned public contracts for CRM-04 and INV-04. | Two operations only; the served JSON contract is not an OpenAPI document. |
| `GET /api/v1/workflows/{id}` | Returns application/task metadata, API version, identifier field, request/response schemas, headers, and error schema. | Contract fields are hand-maintained and need independent review against app behavior. |
| `GET /api/v1/workflows/{id}/state` | Returns synthetic application state for that workflow. | Read-only; local fake data, no authentication/tenant enforcement. |
| `POST /api/v1/workflows/{id}/execute` | Validates strict JSON payload, contract headers, safety policy, and dispatches the API operation. | Only CRM-04 and INV-04; no schema-mutation/repair route or distinct arm adapter. |

The revised 13-request loopback smoke and post-freeze custodian comparison passed: both API workflows matched the project-authored task results and final-state hashes; a same-key replay made no second state change; stale API version, mismatched identifier header, extra payload key, invalid enum, and foreign Origin were rejected; published response/error schemas matched observed responses; and the client report contained no evaluator fields. The enum and identifier-header cases are rejected before backend dispatch. Full artifacts are under `api_smoke_20261123/`. This remains test-double engineering: server configuration's arm label only feeds safety logging, the simulator/oracle are project-authored, and no general-purpose agent, independent adapter, cost measurement, or parity review is involved. The 60 preparation packets have not been updated with these API observations.

## Frozen API field-rename scenario (2026-11-23)

The server can now apply one preselected breaking `field_rename` mutation at
startup through CLI configuration. There is no public mutation endpoint; the
mutation trace records an out-of-band intervention before client requests.
The client reads the changed contracts, derives the new identifier keys, and
submits to both API-channel workflows. In a 12-request smoke, stale v1
contracts and the CRM v2-header/old-payload combination reject before backend
dispatch. The adapted CRM-04 and INV-04 requests match the transformed CRM
result and inventory result plus their project-authored final-state hashes;
the same-key CRM replay makes no second state change. The custodian report and
source hashes are under `api_drift_smoke_20261123/`.

This demonstrates only a fixed synthetic field-rename path over two API tasks.
The client performs a deterministic schema-key substitution; it does not
discover a change autonomously, synthesize or repair a general tool, measure
resources, or establish an API study arm. The simulation and oracle remain
project-authored, all 60 packets remain unchanged, and parity remains 0/12.

## Prior web-only surface finding, from source

`local_pilot_web_app.py` currently exposes:

| Method/path | Behavior | Relevance to arm inputs |
|---|---|---|
| `GET /?workflow_id=...` | Returns server-rendered HTML for one task, including task goal/input, visible current synthetic state, blank task form, and an application/channel label. | A plausible UI surface for later browser-based observation. Current archived pages are HTML source bytes, not browser layout, screenshots, or accessibility observations. |
| `POST /submit` | Accepts `application/x-www-form-urlencoded`, requires the exact local `Origin`, validates form shape, then calls `LocalPilotApp.execute` in process. | Not a JSON API. For tasks whose `task_specs.json` channel is `api`, the in-process call passes `channel="api"` to `PilotEnvironment.run`; the HTTP request itself is still an HTML form submission. |
| `POST /control` | Applies reset or field rename only when the server was started with engineering controls enabled. | Engineering-only fixture mutation, not task or public API access. |

This subsection describes `local_pilot_web_app.py` and predates the separate JSON service. That web server still has no JSON API route; the API-channel distinction in its form handler still calls the simulator in process. The separately implemented API service is described above and is not integrated into the web server.

## Oracle and information boundary

The page-rendering path reads task inputs and current state to produce visible HTML; it does not insert `expected_result`, changed-state paths, oracle hashes, or evaluator outcomes into the baseline page. The post-submission engineering report retains evaluator outputs internally. Do not distribute `task_specs.json` or those reports as public API documentation: they include evaluator targets. The 12 HTML snapshots have no matching API packet, and their static source format does not prove what a person or browser agent visually observed.

## Consequence for the experimental packets

The existing 60 packets are not executable: their public documents and UI/API observations are empty, and required budgets are null. Although a public JSON service now exists for CRM-04/INV-04, its contracts/state are not referenced by any packet; the other ten workflow IDs are not exposed by that service. Calling the HTML form or common in-process `PilotEnvironment.run` method cannot be relabeled as a JSON API observation. A parity row must stay unassessed until actual accessible surfaces and their permissions are frozen and hashed.

## Remaining requirements before API observations can support parity

1. Independently review the hand-maintained public contracts and align request/response/error semantics with the application implementation.
2. Add only the API change/version behavior required by the frozen mutation design; preserve no-oracle client responses and capture a before/after client-visible contract.
3. Build distinct B/C/D callers and keep A/M implementation claims separate; the service's assigned-arm label is logging configuration only.
4. Freeze matched task, initial state, docs, UI/API observations, model/inference and resource budgets, permission policy, and hashes in the arm packets. Mark dimensions N/A only with protocol reasons.
5. Independently inspect actual client-visible responses, safety/permission enforcement, logs, and adapter artifacts before setting any parity cell to assessed.

These requirements remain incomplete. The JSON service does not itself implement an experimental arm, and it does not change PARITY-01 (0/12), Phase 4, or Phase 5 status.
