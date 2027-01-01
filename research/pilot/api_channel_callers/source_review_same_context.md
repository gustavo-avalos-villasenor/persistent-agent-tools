# Same-context adversarial source review: B/C/D API caller matrix

**Date:** 2026-11-23  
**Reviewer classification:** same-context source review by the project author; **not an independent review**.  
**Scope:** `caller_b_fixed.py`, `caller_c_supplied.py`, `caller_d_lifecycle.py`, the shared input/limit artifacts, six principal run pairs, D's same-key replay, and `audit_api_channel_callers.py`.

## Findings and corrections

### Resolved: D's original validation label was too broad

The first D caller set `validated: true` after recursively finding any required
string identifier somewhere in the JSON schema. That could accept a field at
the wrong batch location and implied broader validation than the code did. The
caller now checks the exact expected batch path (`records[*].customer_id` for
CRM-04; `updates[*].sku` for INV-04, using the identifier observed in the
contract). Registry entries explicitly record that this minimal structural
check passed, that full JSON Schema validation was **not** performed, and that
complete payload validation is delegated to the API server. The changed
baseline and replay runs were regenerated; the custodian audit passes 62/62.
This still is not general candidate validation.

### Confirmed: B rejection is pre-dispatch in this fixture

B sends its embedded v1 version/identifier. Under the changed fixture, the
server returns `api_contract_drift`; the server report shows an empty operation
trace, equal before/after application-state hashes, and no state change for
both tasks. This verifies fail-closed behavior for these exact requests and
this project server only.

### Confirmed: C's supplied source is preserved

`c_supplied_tool_v1.json` remains the v1 artifact. The caller writes versioned
maintenance state to a separate run file, where exactly two changes record the
observed CRM-04 and INV-04 contracts. The update is automated fixture code;
there is no separately assigned maintainer and no human-time or maintenance
cost observation. It cannot be interpreted as the protocol's C arm result.

### Confirmed with a narrow interpretation: D exact-key selection and replay

D registers candidates under workflow, API version, and request-schema digest.
After the breaking rename it retains the v1 mappings and registers distinct
v2 mappings. A second request selects the same v2 candidate digests; the
server's same-key idempotency replay leaves state unchanged. The schema digest
and registry selection do not prove candidate semantic completeness: execution
still relies on the same project-authored API server and simulator.

## Remaining risks and claims withheld

- All three callers, the API service, contracts, simulator, and oracle are
  project-authored in this workspace. The 62-check auditor is custodian-side
  code from the same context; its pass is not independent evidence.
- The shared input packet contains only two API workflows. It is not the
  protocol's 12-workflow input set and is not linked into the 60 arm packets.
- The mutation is preselected and explicitly supplied to the test runner.
  C/D callers observe changed contracts, but there is no hidden change
  discovery or held-out acceptance test.
- D derives one identifier key. It does not call an LLM, author application
  operation semantics, perform general repair, or account for construction,
  maintenance, review, or compute resources.
- The service has fixture permissions and no production authentication or
  tenant boundary. These calls do not establish actual arm safety parity.
- Engineering limits are not study budgets. Model settings, assigned-system
  labor, compute charges, study wall-time, an A computer-use agent, human M
  runs, and independent assessment of all 60 cells remain absent.

**Disposition:** retain the artifacts as a bounded API engineering comparison.
Do not update any parity row, claim an independent B/C/D condition, or use this
review to close Phase 4. PARITY-01 remains 0/12.
