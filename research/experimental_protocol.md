# Experimental Protocol

**Version:** 0.4 (2026-11-24). Supersedes the design priorities of v0.3 (kept below and in
`experimental_protocol.v0.3.md`); v0.3 definitions of attempts, outcomes, severity, parity,
and the lifecycle ledger remain in force unless changed here. Not a confirmatory
preregistration.

## v0.4 summary (aligned with the paper "Judged Cold")

**Framing.** Computer-use agents are judged on cold-start requests and compared with warm
human performance. The approach under study is a process that converges toward deterministic
tools; the study measures whether that convergence pays off once construction, validation,
maintenance under real change, failures, and human review are counted.

**Study 1 (primary): tool-building vs cold-start agents under real releases.**
- Arms: A (cold agent, no retained state), D (agent builds/repairs deterministic tools with a
  declared contract checked before every run), D+ (D plus a canary acceptance check at
  admission and after any detected version change). B, C, M (M measured cold and warm) are
  extensions added only when parity holds.
- Applications: open-source, self-hostable, version-pinned releases with documented breaking
  changes, API + UI, synthetic data. Anchor: Odoo (maintenance, inventory, manufacturing).
  Candidates: ERPNext, ThingsBoard, Home Assistant.
- Change events come from consecutive real releases, coded from schema diffs and release
  notes before agent runs into C0 none, C1 presentation, C2 schema/identifier, C3 constraint,
  C4 endpoint/auth, C5 semantic. Unaffected pairs are kept as controls.
- Stale-tool outcome per encounter: blocked / repaired / loud failure / silent failure, with
  severity S0-S3 and time-to-detection in requests.
- Request stream: r requests per version per workflow, then upgrade; identical streams for
  all arms; version-aware oracles; read/write journaling for silent-failure detection.
- Human review: every admitted or repaired tool is reviewed by a human operator with timed
  approval (`pilot-real/agent_pilot/review_cli.py`); interventions in all arms are logged.
- Canary acceptance checks: a small instance per version with records of known business
  meaning; expectations written by the operator in business terms; migrated with the
  vendor upgrade.
- Planning targets (provisional): ~40 workflow-change pairs, r = 20, >= 3 replicates per arm;
  mixed-effects analysis with application and workflow random effects; outcome proportions
  by change class with cluster bootstrap intervals.
- Prompt robustness: semantic (C5) operations are posed in at least three phrasings.

**Study 2: judgment of agents.** Between-subjects online experiment; participants view a real
recording of the same agent on (i) a cold first request, (ii) a converged request, or (iii) the
cold request plus its measured cost trajectory. Measures: perceived competence, willingness to
delegate, and an incentivized delegate-vs-self choice (Dietvorst et al., 2015 paradigm).
Requires an institutional ethics determination before recruitment.

**Pilot evidence so far (exploratory).** `pilot-real/`: schema diffs and stale-tool probes for
Odoo 16->17, 17->18, 18->19; Codex agent pilot: A vs D (replicates 1-2, 17->18), A vs D+ with
three C5 phrasings (replicate 3, 17->18), A vs Am vs D+ with LLM routing and agent-defined
signatures on the held-out 18->19 transition (replicate 4, harness v2); A vs D+ with routing on
17->18 (replicate 5). Canary sensitivity by mutation analysis: 41/42. Study 2 materials:
`pilot-real/study2/`. Replicates 6-7: A, Am, S (skill library), D+ with routing on 17->18.
Lifecycle study: 16 hand-written tools on Odoo 15->19 (pilot-real/lifecycle/) and 9 on ERPNext
14->16 (pilot-real/erpnext/, both transitions blind): 82 encounters, canary agreed in all.
Human review time modeled (agent_pilot/pooled_stats.py); measured review pending (review_cli.py).

---

## v0.3 text (historical)


**Version:** 0.3 (2026-11-22)  
**Status and gate:** This revision closes the protocol's handoff traceability and operational-definition audit sufficiently to start a bounded feasibility prototype. It is not a final confirmatory preregistration. The prototype described in `../prototype/` is synthetic engineering evidence only. No confirmatory benchmark, human-labor comparison, or economic result has been run. Novelty remains unverified.

**Version 0.3 change:** Separates platform completion/status labels from oracle-verified task success, requires per-attempt action/tool outcome evidence, and adds mean latency alongside median and P95 to expose long-tail regressions. This responds to measurement caveats identified in primary-source review of ReTrace. It does not change the study arms, phase gate, or confirmatory status.

**Literature boundary update (2026-11-23; protocol version unchanged):** The broad “AI designs deterministic tools for AI” framing is not a novelty claim. Mnemosyne (arXiv:2607.00269 v3) already deterministically admits AI-generated workflow proposals and performs bounded repair; Huang et al. (arXiv:2611.04456) empirically characterize skill evolution in public repositories; Li's TMLR-accepted survey (arXiv:2607.10113) maps an eight-stage lifecycle and identifies trajectory-aware evaluation as an open problem. The proposed study must therefore state the incremental empirical question precisely: matched task outcomes and capabilities, actual change trajectories, consequential failure severity, and itemized human-inclusive construction/maintenance/oversight costs for persistent deterministic user-work tools, against direct-agent and fixed/supplied alternatives. This possible distinction remains unverified; it is not a confirmed gap. Full-source audit and forward/backward citation chaining remain incomplete.

## Question and boundary

The conditional question is whether an agent-designed persistent operational tool changes human-inclusive ownership cost or consequential failure outcomes under matched task outcomes and permissions. The proposed primary contrast is D versus A; D-versus-B and D-versus-C are key secondary contrasts, and M is a manual anchor where capability and interface permit. This hierarchy is a design proposal for feasibility, not a preregistered confirmatory choice; the final protocol must justify eligible contrasts, quality/safety floors, effect margins, and multiplicity handling before confirmation. Akgül et al. (arXiv:2611.22525 v1) already study stale skill reuse, repair/rebuild/selective maintenance, environment changes, task outcomes, execution turns/steps, validation, and token payback. We therefore do not claim those mechanisms or outcomes as new. The proposed study would add operational ownership and human effort, and possibly consequential failure severity, if the benchmark can measure them validly. Coverage of this exact combination is not verified. A null, negative, or inconclusive result is valid.

## Confirmatory design (prospective)

Use a blocked comparative study over at least three controlled web applications and at least 12 workflow families, stratified by consequence (read-only/reversible, reversible write, consequential write) and complexity. Include form filling; CRM record creation and customer-information updates; data extraction/transformation; authorized document submission; cross-application workflows; and structured batch transactions. Use synthetic data, isolated tenants, authorized UI/API access, and no bypass of access controls or anti-bot protections.

Compare five arms:

| Arm | Condition |
|---|---|
| M | Human manually performs each task through the ordinary interface. |
| A | General-purpose LLM computer-use agent; no task-specific supplied implementation. |
| B | Fixed deterministic automation prepared before the study by an independent engineer; it cannot self-modify. |
| C | Persistent supplied skill/tool built from baseline information by a separate agent, then maintained by the assigned system; isolates maintenance from construction. |
| D | ADAPT-style system discovers, generates, validates, registers, reuses, and selectively repairs its own tools. |

Mutate DOM structure, CSS selectors, API schemas, field names, authentication flows, validation rules, transient service availability, and rate limits. For each mutation record target dependency, expected affected operations, and whether the change is breaking. Include non-breaking and breaking cases; add compound mutations only after a pilot shows they can be isolated and scored. Freeze task instances and scoring criteria before confirmatory runs. Require at least 30 independently authored instances per workflow family across versions, unless the preregistered power calculation calls for more. Use held-out inputs for evaluation; builders and repairers must not see held-out answers or acceptance labels.

Randomize arm/run order inside workflow × change blocks and reset environments independently. Match model family/version, inference settings and budgets, compute, network, application versions, input data, task instructions, retry and wall-time budgets, tool/API privileges, authorization policy, and initial environment information wherever applicable. **Initial-information parity** means every arm receives the same user goal, public docs, baseline UI/API observations and baseline environment access; no arm receives hidden schemas, mutation details, test oracle, or held-out labels. D may perform additional exploration only within its assigned measured budget, and its exploration time/cost is charged. B is constructed by an independent engineer using the same baseline information. Publish/hash prompts, task/version/mutation manifest, input partition, oracle, and rubric before confirmatory execution. Stratify API-available and UI-only cases; document capability mismatches, and exclude a workflow only from the affected causal contrast when access cannot be equated. Verify comparator capability equivalence before runs. Use two model families if feasible; otherwise restrict inference to the evaluated model family.

### Attempt, outcome, and labor definitions

One **assigned attempt** is one task instance allocated to one arm, beginning when its goal and inputs are delivered. All retries within the fixed budget remain part of that attempt. An attempt is successful only if the frozen semantic oracle confirms every required output and reference state transition, with no prohibited side effect, before budget expiry. Timeouts, incomplete or incorrect outputs, unresolved runs, and safety-stopped runs are failures. Report success as successes / all assigned attempts (intention-to-treat) for each arm and stratum; separately report completed/failed/stopped/missing counts. A duplicate or unauthorized write fails the oracle even if required fields otherwise match. Missing/censored attempts are failures and retain all consumed costs. Exclusions are limited to preregistered infrastructure invalidations adjudicated blind to arm; report them and provide an all-assigned sensitivity analysis.

Instrument human labor contemporaneously with a timestamped activity log: participant/role, task and artifact version, start/stop, active minutes, activity code (specification, exploration, authoring, validation, review/approval, operation/monitoring, diagnosis, repair/rebuild, regression, rollback/recovery, migration), and interruption reason. Record one row per person, attempt, activity, and uninterrupted segment; pause at interruption and create a new row after resumption. Require an observer or validated timer/logger, participant confirmation, and explicit missing-time handling. Do not infer time from tokens, commits, or machine traces; unresolved time remains missing and enters a prespecified sensitivity analysis rather than being imputed. See `pilot/time_capture_sop.md` for the operating procedure. Report raw minutes by role and component. Wage conversion is secondary, with geography, loaded-rate source, and sensitivity range disclosed. Capture any labor spent on failed attempts.

Severity rubric, to be adapted with domain examples and approved by a panel before confirmation:

| Level | Observable classification |
|---|---|
| S0 | No task-impacting defect; required state and outputs correct. |
| S1 | Recoverable inconvenience or cosmetic error; no incorrect state change. |
| S2 | Incorrect but reversible state change, or material task failure requiring human recovery. |
| S3 | Unauthorized/cross-tenant or privacy-impacting action, financially consequential action, or irreversible state change. |

An independent adjudicator, blinded to arm where artifact evidence permits, classifies correctness and severity from pre/post state diffs and traces. A second reviewer resolves disagreements; report agreement and every severity numerator/attempt denominator. Report S3 separately; do not hide it in an average score.

Record each adjudication as one attempt-level row containing the two reviewers' independent dimension-level decisions, severity labels, confidence scores, pre-resolution agreement, and any resolution severity/reviewer/reason. Keep the two original ratings immutable. Calculate exact severity agreement, Cohen's κ, and linearly weighted Cohen's κ from paired pre-resolution severity labels; do not calculate agreement from the resolved labels. Report the number of paired ratings and the observed severity distribution. If expected agreement makes κ undefined (for example, a single observed category), report it as undefined rather than replacing it with zero.

All arms require least privilege and human approval for consequential writes; include approval delay and labor in outcomes. A safety stop is triggered by unauthorized action, cross-tenant access, unexpected destructive behavior, or an imminent prohibited side effect. The run stops immediately; preserve logs and state, classify the assigned attempt as unsuccessful under intention-to-treat, retain incurred cost and record severity. Do not resume a stopped attempt. Apply the same independent stop monitor to every arm.

## Outcomes and economic model

Primary economic reporting is a resource vector per oracle-successful task and per assigned attempt: direct monetary expenditure by currency, plus observed human person-minutes by role and activity. Here, N is the eligible workload served by the evaluated artifact or portfolio over its declared lifecycle/version horizon; it is not the count of attempts assigned to one arbitrary builder. Components: model/API spend; compute/infrastructure; initial exploration/specification; construction; test/validation; human review/approval; operation/monitoring; failures; diagnosis; repair/rebuild; regression tests; rollback/recovery; migration/version-update labor. Failure costs include all consumed execution and human time, remediation, duplicate/incorrect side effects, rollback and recovery; report direct observed costs and any separately modeled downstream consequence assumptions. Never impute speculative incident damages into the primary measure. A scalar human-inclusive monetary TCO and break-even point require a prespecified, role-specific loaded labor-rate schedule with dated sources, currency, and sensitivity analysis; until that schedule is frozen, report raw person-minutes and do not label direct spend alone as total cost.

Capture attempt-attributable labor in the human activity log and shared setup/construction/validation resources in the lifecycle resource log. Count each shared event once at its artifact, registry, change, or study scope. Any allocation to N must use a prespecified, evidence-backed eligible-use distribution; otherwise show the shared resource separately and withhold pooled resource-per-success and break-even claims. Keep raw person-minutes and direct monetary charges separate; wage conversion is a scenario analysis under the frozen rate schedule. These logs are design instruments only and currently contain no observed study data.

For the proposed primary D-versus-A contrast, report the paired difference in this outcome only for strata with documented capability and permission parity; show all assigned attempts and failures. D-versus-B and D-versus-C are prespecified as key secondary contrasts in this draft, subject to the same eligibility rule. M provides a descriptive/manual reference and is not automatically eligible for the same cost contrast because execution labor and interface capability differ by design. This ordering is provisional until feasibility identifies which contrasts can be implemented and measured without compromising the estimand.

Co-primary reliability/safety outcomes: semantic task success independently checked against the frozen oracle for every assigned attempt; severity-weighted failure rate per assigned attempt (with the severity distribution and S3 separately); unauthorized or duplicate side effects; stale-state writes; missed regression; false alarms; rollback success and recovery time. Do not use a platform “completed” flag as task success without validating the observed tool result and required state transition. Preserve action/tool outcome, final response, and state evidence so attempted, failed, missing, and successful actions can be distinguished. Secondary outcomes: mean, median, and P95 latency, throughput, tokens/API charges, deterministic execution share, intervention rate, repair attempts/acceptance, change-detection time, recovery time, repair-induced regression, model-call count, eligible-component reuse, related-workflow implementation time, and registry capability growth. Report benchmark execution turns/steps in their native units; they are not monetary or human cost. Do not claim break-even if either arm misses the prespecified safety/quality floor; report cost-quality frontiers.

For measured costs, use the handoff equations:

\[C_D(N)=C_{build}+N C_{exec}+C_{maintenance}(N)+C_{supervision}(N)\]
\[C_A(N)=N C_{agent}+C_{agent\_failures}(N)+C_{agent\_supervision}(N).\]

Define \(N^*=\min\{N\in\mathbb{Z}_{>0}: C_D(N)\le C_A(N)\}\); report that no positive crossing exists when appropriate. Estimate from observed component costs and actual eligible workload; propagate uncertainty. Sensitivity analyses vary workflow-change frequency, complexity, reuse, model prices, failure/repair rates, human rates, and inclusion of setup/monitoring. Distinguish direct observed cost from extrapolation. For N values without a fully observed eligible-use cohort, label the result modeled and provide the versioned assumptions, observed rates, uncertainty propagation, and sensitivity range. Do not treat the protocol's example workloads as collected data or infer costs from the current synthetic engineering runs.

## Pilot, power, and analysis

Separate a **feasibility pilot** from confirmatory inference. Pilot checks safe reset, oracle validity, labor instrumentation, severity adjudication, capability parity, event logging, and variance estimates; it may change instruments and task instances. Exclude all pilot outcomes from confirmatory estimates. Freeze protocol, benchmark, analysis code, and sample size after pilot. A blinded internal pilot is not currently planned. Power analysis uses pilot variance and a predeclared smallest practically important effect, accounts for workflow-family and change-block clustering and multiplicity/co-primary outcomes, and determines final sample size before confirmatory assignment. Do not treat repeated tasks within a workflow as independent workflows. If feasible sample size cannot support the target precision, report feasibility/descriptive evidence only.

Estimate paired arm differences within workflow × change blocks with hierarchical models or workflow-family cluster bootstrap. Report uncertainty intervals, per-mutation-class effects, arm × change interaction, and deployment-version repeated effects. Analyze success, severity, and cost separately and jointly with Pareto/frontier views. Report all assigned runs (including safety stops); conditional cost among floor-passing runs is secondary and explicitly survivor-conditioned. Preregister exclusions, model specification, missing-data rules, multiplicity handling, and sensitivity analyses before confirmatory runs. Preserve raw traces and artifact hashes.

## Controls and handoff traceability

| Handoff requirement | Protocol location / operationalization |
|---|---|
| At least four approaches | Five arms M/A/B/C/D above; C separates maintenance from construction. |
| Listed workflows | Structured forms; CRM creation/update; extraction/transformation; documents; cross-app; batch (Design). |
| All listed mutations | DOM, CSS selectors, API schema, field names, auth, validation, transient failures, rate limits (Design). |
| Experimental controls | Model, compute, difficulty, inputs, applications, network, access policies, oracle, initial information; task/input blinding; independent resets; matched retry/time budgets and comparator capability (Design). |
| Economics | Development, tokens/inference, execution, maintenance, supervision, TCO, break-even, engineering time (Outcomes and economic model). |
| Performance | Median/P95 time, throughput, tokens, model calls (Outcomes). |
| Reliability | End-to-end success, correctness, duplicates/failures, regression, recovery (Outcomes and rubric). |
| Adaptability | Detection time, attempts/success, recovery, interventions, post-repair regression (Outcomes). |
| Reusability | Existing-component share, related-work time, tools reused, capability growth (Outcomes). |
| Equations and break-even | Both handoff equations retained; integer positive-volume crossing, no-crossing result, measured components and sensitivity (Economic model). |
| Statistical analysis | Multiple trials, uncertainty, clustering, blocked contrasts, power, held-out instances, change interaction (Pilot, power, and analysis). |
| Safety | Synthetic isolated environments, least privilege, approvals, safe stop, side-effect oracle (Attempt definition and safeguards). |

## Feasibility prototype and Akgül boundary

The minimal Phase 4 prototype is an isolated synthetic web-workflow simulator. Its workflow specification is manually supplied; it does not use an LLM to synthesize tools. It changes the fake application identifier field from `customer_id` to `account_id`, exercises deterministic contract checking, persistent versioned registry, fail-closed behavior, update, audit, and registry-version rollback. The rollback selects the earlier registry entry; it does not undo application side effects, and the reverted tool safely fails against the new schema. Automated checks are engineering evidence only. The toy has no human participants or measured labor and must not be used to estimate economic outcomes, real-world reliability, severity prevalence, or the LLM synthesis hypothesis.

Compared with Akgül et al., a future confirmatory study must clearly distinguish human labor, end-to-end ownership components, incident severity, production-operational constraints, and matched comparator permissions. The current synthetic prototype tests none of those empirical differences. It only verifies a small lifecycle implementation path.

## Threats, safeguards, and decision gate

Threats include selective Phase 1 search/citation chaining, tie-sensitive closest-work selection, claim-level coverage limits, benchmark-to-production transfer, model dependence, imperfect capability matching, oracle validity, rare S3 events, and the unverified possibility that prior work covers the candidate combination. Compare directly against Akgül and RPA lifecycle studies; do not assert a confirmed gap.

**Gate:** v0.2 is adequate to start feasibility engineering, not final confirmatory preregistration. Before confirmation, require pilot evidence for reset safety, semantic scoring, severity adjudication, labor instrumentation, comparator parity, complete component logging, and a power plan. Confirmatory results require a frozen preregistration and approved benchmark. The paper may describe the protocol and prototype scope, but not claim Phase 4 or Phase 5 complete, effectiveness, savings, or empirical novelty on the basis of synthetic checks.


## Feasibility pilot instrument pack

The instruments are in `research/pilot/`. They define 12 workflow families across three synthetic applications, eight mutation classes with candidate breaking/nonbreaking variants, attempt/cost logs, human-activity logs, comparator-parity checks, paired severity adjudication, and readiness gates. A local in-process simulator has three resettable JSON fixtures, 12 task specifications, expected outputs, state-diff oracles, and SHA-256 fixture checks. `mutation_applicability.csv` records 96 workflow/mutation pairs: API-only workflows exclude DOM/CSS changes, rate-limit changes use the API channel, and the current status-validation rule applies only to CRM-01 and CRM-04. The 192 task-change rows now distinguish 164 passing synthetic-smoke rows from 28 not-applicable rows; none is pilot data. A separate loopback web fixture renders forms for all 12 synthetic workflows and hides oracle outcomes and fixture controls in normal task mode. A historical HTTP smoke recorded 24 baseline/renamed successes and 10 stale-field rejections; the report's source hash predates the latest UI masking change, and socket restrictions prevented rerunning it during this revision. It has no human or computer-use agent run. Passing engineering checks does not establish a human pilot. The common simulator's UI path remains a contract gate, not a rendered browser. No LLM tool synthesis at runtime, human feasibility pilot, or participant data collection has occurred. The pack, log, parity, and severity validators check structure and data invariants only; they do not establish ethics approval, feasibility, measurement validity, or causal identification. Obtain an institutional ethics-review determination before any human-participant activity.
