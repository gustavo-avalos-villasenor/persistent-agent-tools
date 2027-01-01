# Real-application pilot: Odoo 17 -> 18

First step of Study 1 (paper, Section "Study Design"): a real, consecutive
major-release transition of an open-source industrial ERP, with Odoo's
synthetic demo data. No LLM agent is involved yet; the tools are fixed
deterministic operations hand-written against the 17 contract, standing in
for tools an agent would have built.

Reproduce: `./run_probe.sh` (Docker; binds to 127.0.0.1:8069/8070 only).
Stop: `docker compose -p adaptpilot down` (add `-v` to delete databases).

## Versions
- odoo:17.0 (server 17.0-20260908), odoo:18.0 (server 18.0-20261112), postgres:15
- Modules: base, maintenance, stock, mrp; database `pilot`, demo data, admin/admin.

## Files
- `tools/schema_diff.py` -> `schema_diff_17_18.json`: fields_get diff of 9 models (change coding input).
- `tools/stale_tool_probe.py` -> `stale_tool_probe_17_18.json`: v17 tools run unchanged on 17 and 18.
- `tools/contract_check.py` -> `contract_check_17_18.json`: pre-dispatch check of declared field/selection dependencies.
- `tools/semantic_probe.py` -> `semantic_probe_17_18.json`: C5 case the contract check cannot see.

## Results (2026-11-24)
| v17 tool | Change class | Run on 18 unchanged | Contract check on 18 |
|---|---|---|---|
| Create maintenance request | C0 | ok | pass |
| Create storable product (`detailed_type`) | C2 | loud: invalid field | blocked |
| Create storable product (`type='product'`) | C2/C3 | loud: wrong value | blocked |
| Count storable products | C2 | **silent: 0 vs 37** | blocked |
| On-hand stock report | C2 | **silent: 0 vs 1344** | blocked |
| Mark product favorite (`priority`) | C2 | loud: invalid field | blocked |
| Count consumables (`type='consu'`) | C5 | **silent: 41 vs 4** | **pass (missed)** |

All checks pass on 17. Ground truth on 18 is the semantically equivalent
query written for 18 (`is_storable`). Demo data differ slightly between
versions (e.g. 36 vs 37 storable templates), so ground truth is computed per
version.

## Reading
- Writes against a removed field/value fail loudly with no state change.
- Reads/reports with a filter on a removed selection value fail silently.
- A declared-dependency contract check turns all five C2 cases into blocks.
- A semantic change that keeps the value (`consu`: Consumable -> Goods) passes
  the check and produces a 10x wrong count: schema checks are not enough.

## Limitations
One transition, seven hand-written tools, hand-written dependency manifests,
demo data, project-authored ground truth. Not yet an agent study.

## Agent pilot
See `agent_pilot/README.md` (Codex, tool-building vs cold-start, same two instances).

## Lifecycle study (16 tools, Odoo 15-19): see `lifecycle/README.md`
## Pooled statistics and human-review cost model: `agent_pilot/pooled_stats.py` -> `pooled_stats.json`

## Second application: ERPNext v14 -> v15 -> v16 (blind), see `erpnext/README.md`
