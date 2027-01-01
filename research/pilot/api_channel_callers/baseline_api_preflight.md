# CRM-04 and INV-04 baseline API preflight

This engineering preflight fills the observation gap identified by the preparation packet audit. It covers the two existing API-channel workflows and maps them to the protocol's equal initial information requirement for B, C, and D. Formal parity remains **0/12 workflows assessed**.

## Reproduce

From the project root:

```sh
python3 -B research/pilot/api_channel_callers/capture_baseline_api.py \
  --output /tmp/adapt-api-baseline-preflight.json
```

The default first attempts a transient loopback server. In this sandbox it received `PermissionError: [Errno 1] Operation not permitted`. A socket-pair check also received errno 1. The fallback passes HTTP GET request bytes through the existing service handler and parses response bytes with Python's HTTP response parser. It runs the actual public routing and serialization code without transport. A run on a host with loopback access can use `--transport loopback` to require TCP, while `--transport handler` explicitly selects the in-memory path.

The [checked report](baseline_api_preflight.json) records **19/19 checks, 21 HTTP 200 handler responses, and zero execution attempts**. The GETs cover discovery, both workflow contracts, and the public initial state before and after the contract reads on each of three fresh service objects. The before/after response bodies were byte-identical within each service. The runner checked for zero simulator API uses, execution traces, and startup mutations. It hashed exact response body bytes, canonical decoded bodies, and the sources, fixtures, and existing caller evidence named in the report. Volatile response headers and port information are excluded. A second default run produced byte-identical report output with SHA-256 `3c1bb793b5b93d2e1250f8f42f89a12ba49f32e39bb6695be50f641fb3d90196`.

## Initial information crosswalk

| Workflow | Baseline contract and fixture version | Proposed common context SHA-256, identical for B/C/D |
| --- | --- | --- |
| CRM-04 | API 1, `customer_id`, `crm-synth-1.0` | `f63006fc3816229bbd6b8eebf0b4330f38e7f5e43020c9bdee3c160245311548` |
| INV-04 | API 1, `sku`, `inventory-synth-1.0` | `43381a8d024557cdb3bb2a02693f75561e6b4124e0752ebb9231518b6dd5079e` |

Each proposed context identifies the same goal, input payload, application version, channel, API contract and public response hashes. The discovery index and workflow GETs supply public docs. The state GET records a public baseline observation, while the identical version and fixture hash tie it to the existing preparation packets. No task oracle, held-out input, or mutation details were used. The preparation packets themselves still lack these observation and public document fields, adapter IDs, and execution references. The crosswalk supplies a review reference and does not attest to distribution, live access, or equality of the authors' starting information.

- **B fixed:** the existing script uses embedded version and identifier values without fetching the public contract. A future independent constructor needs the same baseline context, and its construction effort needs to be recorded.
- **C supplied:** the supplied v1 map matches both captured contracts. C also fetches the live contract and updates its map through fixture logic, with no measured maintenance labor or assigned system.
- **D lifecycle engineering:** the captured contracts pass the existing required-identifier check. The caller still derives a narrow mapping deterministically and registers it. It does not implement assigned model work, measure exploration, or demonstrate general repair.

Every B/C/D preparation packet for these workflows still has null values for model family/version, inference settings, compute, network conditions, retry, wall-time, tool/API privileges, and exploration budgets. Human construction and maintenance time, monetary budget, and resource use also remain unspecified or unmeasured. The existing five-second request timeout, zero application retries and loopback restriction are engineering settings. The service uses fixture permission constants in its execution boundary, so the preflight does not demonstrate matched authenticated access or privilege configuration. A and M, changed envelopes, separate arm authorship, resets as a study procedure, and independent parity adjudication are outside this result.
