# Lifecycle study: 16 tools across Odoo 15 -> 16 -> 17 -> 18 -> 19

Hand-written deterministic tools (`tools/<op>/vNN/tool.py`; v15 = original, later = repairs),
canary v2 (`canary2.py`, version-aware seeding, business-level expectations, distractors),
runner `run_version.py VERSION [--pre]` (pre = tools as they were before repairing for VERSION),
version-aware reference oracles computed through an independent path (qty_available, raw reads).

Protocol per release: run current tools unchanged (`results/vNN_pre.json`), repair what broke,
verify (`results/vNN.json`). The v15 tool set was frozen before 16 (`freeze/v15_toolset.txt`);
only the 8 tools of `../blind15/` were blind to their transition.

Results (`lifecycle_summary.json`): 64 tool-release encounters; 54 unchanged-correct; 10 broken
(9 loud, 1 retired capability: purchase UoM removed in 19); 0 silent. Canary vs production:
TP 10, TN 54, FP 0, FN 0. 9 repairs, 2-4 changed lines each. Two faulty repair attempts rejected
by the canary (`rejected_repairs/`): naive C5 repair (type='consu' -> 10 instead of 3) and a
first Odoo 19 transfer repair still using a removed field.
