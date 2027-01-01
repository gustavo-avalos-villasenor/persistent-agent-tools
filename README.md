# Persistent Agent Tools Under Software Evolution

Code, logs, and data for:

> Gustavo Eduardo Avalos Villaseñor. *From Reasoning to Verifiable Execution:
> Persistent Agent Tools Under Software Evolution.* Preprint, 2027.
> [doi:10.5281/zenodo.25877164](https://doi.org/10.5281/zenodo.25877164)

The manuscript is in [`paper/main.pdf`](paper/main.pdf).

## Contents

| Path | What it holds |
|---|---|
| `paper/` | LaTeX source and PDF. `paper/build.sh` rebuilds the PDF (LuaLaTeX and BibTeX). |
| `research/` | Study protocol (`experimental_protocol.md`, v0.4), bibliography, literature notes, and the synthetic fixtures and reports (`pilot/`). |
| `prototype/`, `tests/` | Synthetic prototype and its unit tests. |
| `pilot-real/` | Pilot on Odoo 15–19: Compose files with images pinned by digest, schema diffs, and stale-tool probes. |
| `pilot-real/blind15/` | Blind Odoo 15 → 16 test and its freeze record. |
| `pilot-real/lifecycle/`, `pilot-real/erpnext/` | Lifecycle studies; ERPNext 14–16 and its differential tests (`erpnext/semdiff/`). |
| `pilot-real/openupgrade/` | Differential tests of the community migrations to Odoo 18 and 19. |
| `pilot-real/agent_pilot/` | Agent harnesses, canary instance, raw Codex logs, tools built or repaired by the agent, statistics, and the human-review instrument. |

## Running the tests

```sh
python3 -m unittest discover -s tests
```

## OpenUpgrade sources

The OpenUpgrade checkouts are not redistributed here. The migration scripts in
`pilot-real/openupgrade/` expect them at these commits:

```sh
cd pilot-real/openupgrade
git clone https://github.com/OCA/OpenUpgrade src18
git -C src18 checkout 8c5f663d538cb03909d55193422f0e65de74c9e7
git clone https://github.com/OCA/OpenUpgrade src19
git -C src19 checkout 25ba74f42bfdb636f01a84fb87d7e825a0e2440b
```

## Notes on the data

- All ERP databases are disposable test instances with demo or synthetic data.
  Credentials in the Compose files, scripts, and dumps are local test values.
  No participant data are included.
- In five agent logs, the agent read the operator's private global instructions
  file (`CLAUDE.md`). That output was replaced with a `[REDACTED: ...]` marker.
  The logs are `A_s1_total_net_weight_kg_2`, `Ap_s2_total_net_weight_kg_0`, and
  `Ai_s2_total_net_weight_kg_2` (`traceless_semantic/results_20261125_pounds/`),
  `A_s1_total_net_weight_kg_2` (`traceless_semantic/results_20261125_invalidD_grams/`),
  and `A_count_nonstocked_goods_3_production` (`transportability_20261125/`).
- Internal working notes and development logs are omitted, so a few documents
  mention files that are not in this repository.

## License

- Code: [MIT](LICENSE).
- Paper, documentation, logs, and data:
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- Third-party material keeps its own license. This includes the Odoo and ERPNext
  content inside the database dumps and the bibliography style
  `paper/adaptnat.bst`.
