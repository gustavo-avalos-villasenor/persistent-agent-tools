# Blind canary test: Odoo 15 -> 16

Protocol: eight deterministic tools (`tools/`) and a canary (`canary15.py`: seeded records with
known business meaning, business-level expectations, distractor rule) were written and validated
against Odoo 15 only, then frozen (`FREEZE.txt`: timestamp + sha256) before Odoo 16 was compared
with 15. Afterwards: canary seeded on 16 with the unchanged script, frozen tools run on the 16
canary and on 16 production (`blind16_raw.json`), production judged by independent oracles
written after the freeze (`blind16_eval.py` -> `blind16_eval.json`).

Result: 1/8 tools broke on 16 (internal_transfer: stock.move.line product_uom_qty renamed to
reserved_uom_qty -> transfer cannot be validated; loud; leaves a pending picking). The canary
flagged exactly that tool and passed the 7 correct ones: 8/8 agreement, 0 false alarms.
The break was loud, so this shows specificity/agreement on an unseen real change; sensitivity to
silent faults is from mutation analysis (`../agent_pilot/heldout/`).
Schema diff: `../schema_diff_15_16.json`. Odoo 15 runs on 127.0.0.1:8073.
