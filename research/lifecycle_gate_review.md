# Deterministic lifecycle gate: engineering review

**Status:** candidate policy implementation; synthetic checks only. This is not an empirically validated decision rule or a novelty claim.

## Purpose

The gate receives an agent-proposed task intent and an explicit registry/cost context. It deterministically chooses among reuse, repair, generate, direct-agent execution, and abstention. The gate is a safety/economic admission layer; it does not synthesize a tool, infer permissions, or prove that a proposed implementation is correct.

## Decision rules

1. Reject unknown consequence classes, unverified authorization, missing permissions, and consequential writes without human approval.
2. Require a known capability, environment fingerprint, input schema, and schema confidence at or above 0.98. Ambiguous context routes to direct-agent execution when allowed, otherwise abstains.
3. Reuse only a validated, safety-floor-passing registry entry with exact capability, environment, input-schema, and permission matches. Ties are resolved deterministically by highest version and then tool identifier.
4. For a nonmatching contract, require held-out candidate tests and cost-estimate confidence of at least 0.80. Consider repair only for an existing same-capability tool and when repair is allowed; consider generation when generation is allowed.
5. Candidate economics use `saving_per_reuse = direct_agent_cost - tool_execution_cost - maintenance_cost_per_reuse`. If savings are nonpositive or inputs are invalid, do not admit build/repair. Otherwise the threshold is `ceil((setup_cost + validation_cost) / saving_per_reuse)`, with setup cost equal to repair or build cost. Admit only if projected eligible reuse reaches the threshold; among viable options choose the lowest setup cost, then lowest threshold, then repair on an exact tie.
6. If candidates are economically viable in principle but projected reuse is below threshold, route to direct-agent execution. If no safe fallback is allowed, abstain.

## Illustrative calculation and test evidence

The unit fixture uses build cost 12, repair cost 4, validation cost 3, tool execution cost 0.5, direct-agent cost 2, and maintenance cost 0.2 per reuse. The assumed net saving is 1.3 per eligible reuse. Thus generation requires `ceil((12 + 3) / 1.3) = 12` eligible reuses; repair requires `ceil((4 + 3) / 1.3) = 6`. These values are chosen fixtures, not observations.

The nine focused unit tests cover exact safe reuse, generation and repair thresholds, cheaper-option selection, held-out-test and cost-evidence gates, permission/approval abstention, uncertain schemas, and deterministic version tie-breaking. They demonstrate implementation behavior under the encoded inputs only. The projected reuse count, estimate confidence, and cost fields are trusted inputs; the code does not estimate them or account for uncertainty distributions, changing demand, repair quality, failure externalities, or discounting.

## Critical assessment and next evidence

This implementation is a decision rule, not an intelligent orchestrator. “Direct agent” is only a modeled outcome, not a measured baseline. The rule assumes comparable cost units, stable eligible reuse demand, and that validation cost and expected savings are known. A production or research evaluation would need observed construction, repair, validation, runtime, maintenance, and human-review effort; matched task quality and permissions; explicit uncertainty/sensitivity analysis; and adverse-outcome costs. Independent reviewers should also verify the safety floor and held-out test adequacy.

Accordingly, this artifact is useful as an auditable engineering hypothesis and as a source of testable policy cases. It does not support an effectiveness, lifecycle-savings, safety, or novelty claim. Phase 4 remains in progress; Phase 5 has not started.
