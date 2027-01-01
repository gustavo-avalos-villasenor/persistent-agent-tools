# Phase 1 readiness checklist

## Requirement-by-requirement package audit (2026-11-22)

The current status and gate decision are recorded immediately below this
audit. Later sections headed “Historical” or “superseded” preserve prior
iteration snapshots and do not describe the active phase.

This audit checks the current artifacts against the Phase 1 requirements; it
does not treat a large selective sample as an exhaustive or systematic review.

| Handoff requirement | Current audit result | Evidence and gate implication |
|---|---|---|
| Verify the six handoff-named works | Complete for the named set | All six have primary-record checks in the metadata audit. Claim support varies by source and is not generalized beyond what each inspected record supports. |
| Search relevant literature and implementations | Complete as a bounded exploratory baseline | The search log records exploratory queries, screens, and access limits. Coverage and citation chaining remain selective; no systematic or exhaustive claim is made. These are residual risks carried to Phase 2 and any eventual study. |
| Verify citations against primary sources | Partial | Metadata audit contains 70 records (69 Verified, one Partial). This verifies recorded metadata status, not every claim in every paper. The author-transliteration conflict remains explicit. AutoRPA claim-level cost/evaluation language has now also been reopened against its complete primary paper. |
| Build a related-work matrix | Complete as an artifact | Matrix has 70 data rows, 12 columns, and consistent CSV width. It documents provenance and limitations; sample selection remains bounded. |
| Identify five closest approaches | Complete as a provisional, tie-aware shortlist | The 29-candidate rubric identifies tied high-scoring systems and cutoff ties. The selection is a sorting aid, not a stable five-item ranking; broader citation coverage could alter it. |
| Assess whether the architecture already exists | Complete as a bounded assessment; no novelty finding | The assessment withdraws broad novelty claims and records direct overlap. Whether the narrower joint lifecycle question is covered remains unverified. |
| Propose up to three defensible contributions and a recommendation | Complete as conditional assessment | Candidate ideas and the preferred lifecycle evaluation are stated with overlap and uncertainty disclosed. Recommendation: proceed only as a falsifiable empirical question; make no novelty claim. |
| Up-to-date coverage through November 2026 | Complete within the declared bounded search | Sources through the review date are represented; searching is exploratory, not exhaustive, and forward-citation coverage is incomplete. |
| Phase 1 critical audit and readiness gate | Complete for a bounded exploratory baseline | Cross-artifact inventory/citation checks pass; broad claim-level reopening and citation chaining remain incomplete. A manuscript block after `\end{document}` was removed because its substantive points already appear in the body; the rebuilt PDF and bibliography logs are clean. |
| Later phases | Authorized progression | Phase 2 is substantively assessed on this bounded baseline; Phase 3 protocol design is active. Residual search and evidence risks are threats to validity and targeted Phase 2 search work, not a bar to progression. |

## Inventory update (2026-11-23)

The matrix and metadata audit now each contain 70 records (12 and 6 columns respectively); the bibliography has 70 entries (69 metadata records Verified, one Partial). Recent additions include Mnemosyne, Huang et al., Li, Hu et al. on online computer-use skill evolution, and Yoon et al. (MAGE) on computer-use adaptation costs. The latest two full-text checks establish adjacent longitudinal-evolution and adaptation-resource evidence but do not measure human-inclusive ownership cost for deterministic workflow tools. Phase 1 remains bounded and selective; claim-level verification and citation chaining remain incomplete.

## Current status

- Phase 1 bounded exploratory baseline: **complete**, not systematic or exhaustive.
- Phase 2 bounded gap assessment: **substantively complete**; novelty remains unverified after direct prior art from Akgül et al.
- Phase 3 protocol v0.3: **audited against handoff requirements and adequate to start feasibility engineering**, but not a final confirmatory preregistration. Version 0.3 distinguishes platform completion labels from oracle-verified task outcomes and requires mean, median, and P95 latency.
- Phase 4: **in progress**, limited to a local synthetic prototype and automated engineering checks. The tool specification is manually supplied, not AI-generated. Pilot instrument templates are drafted but have no data and do not authorize collection.
- Phase 5: **not started**. No human labor, economic outcomes, or confirmatory results have been measured. Phase 6 remains a research-status manuscript.

The prototype exercises a real `customer_id` to `account_id` schema mutation, validates a candidate contract before activation, stores versioned registry state via atomic replacement, fails closed on stale or invalid contracts, records audit events, and supports registry-version rollback. Registry rollback does not undo application-side records; a reactivated stale tool fails closed. Three automated engineering checks pass. The pilot-pack structural validator also passes for 12 workflows, 3 apps, 8 mutation classes, 192 candidate change cells, and 60 arm-parity rows. This is a file-structure check only. All four Phase 1 coverage risks remain active threats to validity.

**Gate decision: Phase 1 bounded exploratory baseline complete.** This is not
systematic-review completion, exhaustive search, full-source claim verification,
or a novelty finding. The baseline is coherent enough to support Phase 2
because its artifact inventories reconcile and its central claim is explicitly
conditional. Residual risks are (1) selective search and database coverage,
(2) incomplete backward/forward citation chaining, (3) a provisional closest-
five shortlist with cutoff ties, and (4) claim-level coverage limits across
the 70-source corpus. Carry all four as threats to validity; target the
highest-proximity operational-tool studies and newly surfaced citations during
Phase 2. Do not describe the review as systematic or exhaustive.

The latest bounded forward-citation check verified that Xi's *Persona--Execution
Separation* (arXiv:2608.27427 v2) cites Progressive Crystallization as a
temporal workflow-lifecycle comparator. Its development/pilot governance
mechanism checks do not independently validate Malik's production cost or
safety claims. The review also added Bilal et al.'s 2026 arXiv review as
adjacent counterevidence against a generic operational-agent metrics protocol;
that review does not study persistent deterministic user-work tools. These
additions improve the bounded evidence base but do not complete broad forward
citation chaining or claim-level reopening.

This historical checklist row describes statuses before the bounded baseline
closure above. “Partial” source-wide claim verification remains an explicit
residual limitation; it is not a blocker to the bounded exploratory gate.

| Handoff requirement | Status | Evidence / remaining work |
|---|---|---|
| Verify the six handoff-named works | Complete (bounded source check) | The six named works (LATM, Voyager, Toolformer, SWE-agent, WebArena, OSWorld) each have a primary-record check in `metadata_audit.csv`; claim support varies from abstract/proceedings metadata to full-paper inspection. This does not make the broader Phase 1 review complete. |
| Search relevant literature and implementations | Partial | Exploratory queries, inclusion rules, and access limits in `search_log.md`; coverage is selective and citation chaining incomplete. One forward citation from Progressive Crystallization to Xi's PES paper is verified, but broad citation chaining remains incomplete. |
| Verify citations against primary sources | Partial | Xi's PES full text and reference 22 were inspected for the verified forward citation; the source's evidence boundary was also checked. Existing package records were not all reopened this iteration. Provenance notes remain in `bibliography.bib`, `literature_review.md`, and `search_log.md`. |
| Build a related-work matrix | Complete (bounded artifact check) | `related_work_matrix.csv`; 62 works and 12 columns, with consistent row widths. The sample is selective and not exhaustive. |
| Identify five closest approaches | Partial | The 29-candidate mechanism rubric includes Progressive Crystallization (11/12), tied with ActionEngine, AutoRPA, and DroidTool; ties expand equal-weight, reuse-weighted, and maintenance-weighted cutoffs. Selection remains provisional pending broader citation chaining. |
| Assess whether architecture already exists | Partial | Novelty assessment and paper document strong overlap in generation, reuse, skill evolution, repair, and authorization; full lifecycle combination remains unresolved. |
| Propose up to three defensible contributions and recommendation | Partial | `novelty_assessment.md` retains three conditional candidates and the empirical lifecycle evaluation recommendation; API evolution and approval work add counterevidence. No novelty established. |
| Up-to-date coverage through November 2026 | Partial | Bounded 2026 additions include skill memory, API evolution, authorization, and repair; no exhaustive or systematic search. |
| Experimental design and phases 3–6 | Staged, with feasibility prototype started | Phase 3 v0.2 is ready for feasibility engineering only. Local synthetic engineering checks exist; Phase 4 is not complete, Phase 5 has not started, and Phase 6 remains a draft under revision. |

## Latest gate audit (2026-11-22)

The AutoRPA claim-level audit reopened the official ICML/PMLR record and the
complete primary paper. The stated approximate four-task amortization is
construction-token overhead, not total-cost or human-labor payback. The default
build uses three task instances per type, the full execution condition can
fall back to ReAct, and code-only runs still use model grounding calls. The
paper documents a MiniWoB++ multi-layout case that passed build verification
but failed to generalize to test tasks. These limits now appear in the matrix,
literature review, and paper. This correction sharpens the token-economics
counterevidence; it does not resolve the broader Phase 1 gate.

The ReTrace claim audit confirms that its approximately 75-run result is an
estimated cross-setting payback: the $2.32 build estimate comes from
tau-squared Bench, while the $0.031 per-task saving comes from its internal
platform comparison. Enterprise construction uses a more expensive model.
Repair uses labeled training failures, not observed post-deployment SOP/tool
changes. This sharpens the cost and repair boundaries but does not resolve
coverage, metadata, closest-work, or novelty-assessment readiness items.

**Historical gate decision (superseded): Phase 1 remains open.** The bounded
exploratory-baseline closure above supersedes this earlier decision. Search
coverage and forward citation chaining remain selective, the closest-five
selection remains provisional, and not all source claims received a final
systematic audit; these are now recorded as residual risks, not blockers.

Bilal et al. (arXiv v4, 2026-10-05) add adjacent review-level counterevidence: they propose cost, latency, rollback, drift, and human-intervention metrics, which weakens a generic evaluation-protocol contribution. This is not a validated TCO method for persistent user-work tools. The inspected v4 does not cite Progressive Crystallization; the February 2027 journal metadata shown in its HTML is not treated as published in this 2026 review. Xi's PES paper does cite Progressive Crystallization in related work, but only as a distinct temporal lifecycle comparator; it supplies no independent outcome validation.

**Historical status (superseded by the bounded-baseline closure above):** Phase 1 was not complete. A reviewer correction previously misread the six criteria as seven by
counting a duplicated conformance/regression score. The extra score has been
removed; totals and sensitivity summaries again sum the six named criteria.
This remains a qualitative, source-bounded sorting aid. Progressive Crystallization
directly documents agent-discovered workflow promotion, regression demotion,
one production failure after a firmware output-format change, and a platform cost
trend. Its single-system observational report requires human review of promoted logic but does not quantify its labor; the
observational trend does not establish causation or human-inclusive cost. ReTrace now directly
combines operational workflow distillation, task-cost comparison,
labeled-failure repair, and estimated payback; its payback uses a
construction-cost estimate transferred from a public benchmark. Together with
ActionEngine, AutoRPA, PACE, traditional RPA lifecycle cases, and testing-suite
maintenance studies, this rules out broad novelty claims for workflow
compilation, task-cost comparison, repair, payback, governance, or maintenance
as research topics. The only remaining candidate is human-inclusive ownership
under actual operational changes, still unverified. The rubric includes
ReTrace and its expanded cutoff ties.

Chundru's *Agentic Compilation* and Wu et al.'s ANIS (*A Decade in a Day*, arXiv:2610.15765) are included as
close prior art: it compiles intent and DOM into deterministic workflows and
reports inference-cost amortization; ANIS synthesizes verified persistent agent-facing interfaces. These mechanisms alone
non-novel. Its small internal benchmark and cost analysis omit compilation
labor, human patch cost, longitudinal change rates, and total ownership cost.
The joint lifecycle boundary remains only a candidate search question; no
novelty is established.

This reviewer pass adds a peer-reviewed Computer Use efficiency study, a
matched GUI/skill-mediated CLI benchmark, and an API/GUI/hybrid benchmark.
Computer Use inefficiency is directly supported for the studied agents and
tasks, but profiling attributes most latency to model calls; the modality
benchmark reports that skill coverage and workflow structure change both
success and runtime. A generic GUI-versus-programmatic comparison is therefore
not a defensible contribution. The closest-work rubric has since been rescored with six named criteria;
continue checking whether the agent-driven skill/tool lifecycle cost boundary
is already covered elsewhere.

The next bounded pass rechecked EvolveTool-Bench's complete v2 paper and found
that its generated-tool audit trace is explicitly proposed for post-deployment
monitoring, extending prior coverage beyond conformance/reuse/regression
metrics. The rubric notes this partial monitoring contribution under
artifact observability but assigns it no lifecycle-cost points. EvolveTool
still does not measure construction/upkeep labor or human oversight, and its empirical pilot does not evaluate repair
after real upstream workflow changes. Search for the joint operational
ownership-cost question remains incomplete; citation-index links did not yield
a comprehensive forward-citation list. A bounded backward chain is now
confirmed: ANIS cites CLI-Anything, but forward citation chaining for the
closest works remains incomplete.

Metadata auditing is partial: the current package has 62 bibliography/matrix
records, of which 61 are Verified and one is Partial. The remaining partial is
the conflicting author transliteration for the deprecated-API study; both
primary sources are retained without silently normalizing the spelling. The
Prucha publisher metadata is verified, although direct full-text access remains
blocked and detailed results are based on arXiv v1. Sawada et al.'s arXiv
metadata and EASE 2026 presentation are verified; the package cites the arXiv
version and does not assert a proceedings DOI. Details are in
`research/metadata_audit.csv`. This iteration verified one forward citation route:
SkillRevise (Findings of EMNLP 2026) cites SkillCraft and evaluates bounded,
execution-grounded revision of initially authored procedural skills. This
adds skill-revision counterevidence but not deterministic application-tool
maintenance or full ownership cost. This review also added ECLAIR as enterprise workflow/RPA baseline evidence,
without treating its model-driven execution as deterministic tools. It added
CoEvoSkills, which
co-evolves multi-file skills with a surrogate verifier, and EvoSkill-GUI, which
revises reusable GUI skills at inference time and reports token cost. Both make
broad claims to skill evolution or GUI skill maintenance untenable, but neither
measures deterministic application-tool ownership economics. The six-criterion
rubric totals and sensitivity scores were restored after a reviewer mistake
that had inserted a duplicate score; the worker's original six-criterion
calculation was correct. Citation-index routes for a comprehensive forward
list remain unavailable; confirmed backward links do not complete citation
chaining. Treat discovery failures as access limits, not negative evidence.


Latest reviewer addition: *A Decade in a Day* (arXiv:2610.15765) directly
challenges novelty for synthesized persistent agent-facing interfaces. It
reports generation wall time and token-use results but not full ownership cost
or post-update maintenance. At that update, the bounded sample had 35 records and the rubric had 18
candidates. Phase 1 remains open.

DMI (EuroSys 2026) adds a peer-reviewed deterministic UI-layer comparator
with measured task/runtime gains and manual per-application setup cost. It
does not establish generated workflow-tool lifecycle economics. The current
Current inventory after this iteration: 62 matrix records, 62 metadata-audit records (61 Verified, one Partial), 62 unique BibTeX entries, and 29 rubric candidates. Sawada et al.'s EASE presentation and Prucha et al.'s publisher metadata are verified with their remaining version/access limits disclosed; only the deprecated-API author transliteration remains Partial. These additions broaden the counterevidence but do not assess generated operational tools. FlashScript and SKILL-DISCO add direct trace-compilation prior art; Progressive Crystallization and ReTrace remain direct operational prior art. The companion report adds architecture counterevidence, but its quantitative claims are not independently auditable from the disclosed paper. Phase 1 remains open.


Earlier bounded pass (before AutoRPA/TraceCompiler): added DroidTool, PACE, and PhoneCLI. DroidTool
materially challenges broad tool-generation, deterministic execution, test,
repair, and reuse novelty; PACE covers compile payback and drift-aware timing
while explicitly excluding human labor, latency, device use, and maintenance;
PhoneCLI establishes deterministic mobile-navigation compilation. The joint
ownership-lifecycle question remains unverified. The matrix now has 39 works,
the metadata audit has 39 records (37 verified, two partial), and the rubric
has 22 candidates. Phase 1 remains open.


AutoRPA (ICML 2026) now establishes generated GUI-RPA synthesis, iterative
repair, and an approximate four-task token payback. TraceCompiler further
establishes mostly deterministic trace compilation and selective abstention,
while explicitly leaving build economics and drift maintenance unevaluated. The
novelty question is therefore narrower: whether full ownership accounting that
includes human setup and real post-deployment maintenance is already studied.
At this historical update the sample had 47 matrix/bibliography records and 27 rubric candidates. Current totals are 49 records and 29 candidates after FlashScript and SKILL-DISCO. The residual human-inclusive actual-change question remains unverified. Phase 1 remains open.


Huynh and Lindgren's 2026 systematic review of conventional RPA adds organizational implementation, post-implementation, and governance synthesis as adjacent counterevidence. It does not measure agent-generated tool economics.


Latest bounded addition: Lee's *Practical Limits of Autonomous Test Repair* (arXiv:2605.01471 v1) is adjacent UI-test reliability counterevidence, not persistent user-work automation. Its primary text reports 50% semantically strict convergence after excluding assertion weakening/test deletion and 38% non-executable reports. Its mean iteration count is inconsistent across source views: the arXiv HTML full-text abstract says 4.4, while the arXiv abstract record, evaluation table, and conclusion say 3.4; the review does not use the mean. This increases the source inventory to 62 (61 Verified, one Partial) and does not change the Phase 1 gate.

**Latest claim-level correction (2026-11-22):** Reopened Progressive
Crystallization's complete primary text. Its failure/regression demotion is
automatic, but Table II and Section IX require human review before promotion
to fully deterministic Type 1 execution. The paper's broad wording that no
human decides when to switch does not remove this documented promotion gate.
The reported >70% per-incident agent-cost decline is a platform-level,
uncontrolled eight-month observation; it is not matched causal evidence or
human-inclusive ownership cost. This sharpens the direct-prior-art boundary
without closing the Phase 1 coverage and claim-audit requirements.
