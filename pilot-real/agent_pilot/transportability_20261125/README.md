# Transportability of a canary check for reasoning sessions (2026-11-25)

Question: if one cold reasoning session answers correctly on the canary, is an independent session
on production also correct? Odoo 18, C5 phrasings 1 and 3, gpt-5.6-luna low, harness2 prompts.
Canary truth 3, production truth 4. `run.py 6 3` → `results.jsonl`, `summary.json`, `logs/`.

| Arm | Pairs | Canary correct | Production correct given canary correct |
|---|---|---|---|
| A (cold) | 12 | 2 | 0/2 |
| Ai (cold + introspection) | 6 | 6 | 5/6 |

The two correct production answers of A followed wrong canary answers. The `core filter` comparison
in `summary.json` is a text heuristic over command logs and is only indicative.
Log-based complement (pilot replicates 1–7, reads, same request and truth): after the 17→18
change, P(another session correct | one correct) = 0.79 for A (48 ordered pairs) vs 0.97 for D
(80); with no change both are 1.00.
