# Study 2 materials: how people judge computer-use agents

Status: **materials ready, not run.** Requires an institutional ethics determination
before any recruitment. No participant data exist.

## Design
Between-subjects, three conditions, online. Each participant reads one stimulus built from
a *real* pilot run (`make_stimuli.py`; Odoo 18, request "register a corrective maintenance
request for Conveyor C-204"):

| Condition | Stimulus | Source |
|---|---|---|
| cold | the agent's actual command sequence on its first encounter, total 46 s | run4 A, v18, request 2 |
| converged | the same request served by its validated tool, total 5 s | run4 D, v18, request 2 |
| cold + trajectory | the cold stimulus plus the measured cumulative-time curve of the next requests (cold agent vs tool-building agent) | run3, maintenance |

## Measures (see questionnaire.md)
- Perceived competence: 5 items, 7-point scale (primary DV 1).
- Willingness to delegate future requests: 3 items, 7-point (secondary).
- Incentivized choice (primary DV 2): delegate the next 10 requests to the agent, or do them
  yourself; bonus tied to accuracy of the chosen option (Dietvorst et al., 2015 paradigm).
- Manipulation check (recall of duration), attention check, prior AI use, demographics.

## Hypotheses (prereg.md)
H4a competence(cold) < competence(converged). H4b showing the trajectory reduces the gap:
competence(cold+trajectory) > competence(cold). H4c delegation choice follows the same order.

## Sample size
Two primary contrasts, Bonferroni alpha = .025 each, power .80:
d = 0.4 -> 119 per group; delegation 40% vs 60% -> 118 per group. Plan: 120 per group
(360 total), excluding failed attention checks (pre-specified).

## Files
`make_stimuli.py` -> `stimuli/{cold,converged,trajectory}.html`, `questionnaire.md`, `prereg.md`.
