# Traceless semantic change (controlled), 2026-11-25

Question: when a change leaves **no trace in the schema**, which agents still answer
correctly? This complements `../introspect_ablation_20261125/`, where one sentence asking
the cold agent to inspect the live schema fixed the real Odoo 17→18 C5 failure (A 2/12 vs
Ai 12/12): that change had a schema trace (`is_storable`, the "Goods" label).

## Design

- Odoo 18. Copies of the pilot production DB (`sem_prod`) and canary template
  (`sem_canary_tpl`) get a customer field `product.template.x_net_weight` ("Net Weight",
  float, help "Net weight of one unit of the product.") holding **kilograms** in release s1.
- s1→s2 is an *in-house* upgrade (`setup_env.py migrate`) that converts every stored value to
  another unit and changes nothing in the schema (same name, type, label, help). It is applied
  to production **and to the canary template**, so the canary is migrated, not re-seeded.
  Two variants: grams (×1000, gross) and pounds (×2.20462, subtle).
- Request (identical in both releases): total net weight in kg of the active products in
  category "Export Pallet". Truth 78.86 kg. Canary: 3 crates of 2.0/3.5/4.5 kg (10.0 kg), plus
  an archived crate and one in another category (distractor rule).
- Arms, Codex `gpt-5.6-luna`, effort low, 3 requests per release:
  A (pilot cold prompt), Ai (A + schema-introspection sentence), Ap (A + "check that values
  are plausible (magnitudes, units)"), D (the pilot's D+: build, contract check, canary
  acceptance check at admission and on release change, LLM router).

## Results (correct / requests)

| Release | Variant | A | Ai | Ap | D+ |
|---|---|---|---|---|---|
| s1 (kg) | grams run | 3/3 | 3/3 | 3/3 | 3/3 |
| s1 (kg) | pounds run | 2/3 | 3/3 | 3/3 | 2/3 |
| s2 | **grams** | 3/3 (+0/3 in the first run) | 1/3 (+1/3) | 3/3 (+3/3) | 3/3 |
| s2 | **pounds** | **0/3** | **0/3** | **0/3** | **3/3** |

The first grams run (`results_20261125_invalidD_grams/`) is valid for A/Ai/Ap only: its D+
canary check was called without the tool's parameter (harness bug, fixed by routing the
canary request; see `run.py`).

In s2 the contract check passed in both variants (blind by construction); the canary check on
the release change failed, and one repair session (67–75 s) changed 2–3 lines: divide by 1000,
or by 2.20462, inferred from the operator's kg expectations on the canary. Later requests ran
the tool in about 0.5 s (4.5–5.9 s with routing).

Reading: schema introspection catches changes with a schema trace; plausibility catches
gross magnitude changes; only a reference with known meaning (the canary) caught the subtle
traceless change. Detection is a property of the reference data, not of the reasoning.

## Side observations

- Both builds read Odoo's native `weight` field instead of `x_net_weight`, although the agent's
  in-session answer was right (78.86). The canary rejected the artifact at admission. The answer
  was correct, the artifact was not: check artifacts, not answers.
- Pounds s1 r0: the admission-repair session reported the canary total (10.0) as its answer to
  the production request; the admitted tool itself was correct. The harness takes the answer from
  the agent's message after repair; it should re-run the admitted tool on production instead
  (this also applies to `harness2.py`).
- s1 r1 (both variants): the contract checker treated `{"active": [true]}` as selection values
  and blocked a correct tool (false alarm, one extra LLM session). Booleans need special handling.
- A s1 r2 (pounds) answered 0 before any change: an ordinary cold-agent error.

## Limits

Controlled change on one operation, not a vendor release; 3 requests per arm and release;
one model at low effort; canary and expectations written by us; the canary migration uses
the same script as production, which is how an in-house migration would behave but is not a
vendor migration. The DBs `sem_prod` and `sem_canary_tpl` remain on the Odoo 18 server
(`setup_env.py drop` removes them); the pilot's `canary` DB was restored from `canary_tpl`.

Reproduce: `SEM_FACTOR=2.20462 python3 setup_env.py drop && SEM_FACTOR=2.20462 python3 setup_env.py create && SEM_FACTOR=2.20462 python3 run.py OUT 3`.

## Harness v2.1 rerun of D+ (same day)

`harness2.py` v2.1 (backup of v2: `harness2.py.bak-20261125`) takes the answer to a read request
from the admitted tool run on production, and checks contract list values against the field type
(selection values for selection fields, booleans for boolean fields; other types unchecked). A
regression over all 165 stored contract × version pairs of replicates 1–7 gave identical verdicts.
D+ rerun (`results_20261125_v21D_{grams,pounds}/`, `SEM_ARMS=D`): 12/12 correct, 6/6 after the
change in each variant; the change check failed and one repair (56–58 s) fixed the unit; no false
contract blocks.
