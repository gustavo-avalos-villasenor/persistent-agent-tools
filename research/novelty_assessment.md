# Preliminary novelty assessment

## Current assessment

The broad premise—AI-generated executable tools that are validated, persisted, and reused to reduce later agent work—is established prior art. Sabouri et al.'s *FlashScript* (arXiv:2610.33876) compiles agent sessions into parameterized neuro-symbolic programs with scoped typed model calls and reports repeated-call consistency, token/runtime reductions, and same-template generalization. In its evaluation, a separate coding agent writes the artifacts from selected trajectories and instructions; this construction effort is outside the reported per-run comparison. *SKILL-DISCO* (arXiv:2606.26669) compiles reusable parameterized control-flow subgraphs into executable, verifiable skills in FSM-defined scenarios. These further rule out novelty claims for trace-to-program synthesis, localized model judgment, reusable executable workflows, or their run-time efficiency in general; neither source measures human-inclusive actual-change ownership cost. Malik's *Progressive Crystallization* adds a direct operational-lifecycle counterexample: it captures agent-discovered playbooks, promotes them to deterministic execution using evidence thresholds, generates acceptance tests, and demotes on failure or regression. Its single-system report associates an increased deterministic share with lower per-incident agent costs. Evidence-gated promotion/demotion and production cost reduction therefore cannot be presented as absent mechanisms. Malik’s companion architecture paper (arXiv:2606.09122 v1) further describes runbook-derived persistent skills, deterministic execution, verification, authorization, rollback, and progressive trust in a claimed production deployment. Its >90% resolution and two-orders-of-magnitude time-improvement claims lack disclosed denominators, matched protocol, raw data, and reproducible cost analysis; treat them as author-reported rather than independently established outcomes. This strengthens architectural counterevidence but does not verify ADAPT-style tool synthesis or human-inclusive ownership economics. ActionEngine constructs reusable application-level state-machine memory, compiles deterministic web-agent programs, repairs stale operations, persists those repairs, and estimates construction-cost payback. ReTrace distills SOPs and agent reasoning into planner-free operational workflows, repairs against labeled training failures, and compares task costs. LATM and Voyager cover reusable executable artifacts; CLI-Anything and ANIS synthesize persistent agent-facing interfaces; AutoRPA generates reusable GUI automation functions and repairs them; DroidTool generates deterministic app-state tools with relational tests and iterative repair; Agentic Compilation and TraceCompiler compile intent or traces into deterministic or mostly deterministic workflows; PhoneCLI compiles mobile navigation; and DMI provides a fixed deterministic UI intermediary. SkillCraft and related skill-evolution work add composition, persistence, testing, and maintenance counterevidence. ADAPT cannot claim this architecture, persistent repair, or compute-only construction payback as novel.

The economic claim also requires a narrower formulation. ActionEngine estimates compute-cost break-even after 39--101 tasks, AutoRPA estimates token payback after about four deployed tasks, PACE measures successful and failed compilation costs, per-use savings, drift, and online timing, and ReTrace reports operational task costs plus an estimated break-even of about 75 executions. Therefore “no prior work measures break-even/payback” and “no operational workflow study measures task cost” are contradicted. ReTrace is particularly close: it distills SOPs and agent traces into reusable planner-free workflows, evaluates 79 production-platform procedures, and repairs against labeled training failures. Its roughly 75-run figure applies a $2.32 tau-squared Bench construction estimate to a $0.031 internal per-task saving; the authors state enterprise construction uses a more expensive model. It is estimated cross-setting payback, not measured enterprise break-even. The internal comparison reports lower median time (68s to 37s) but higher mean time (153s to 163s), and platform completion labels include runs with failed or absent task outcomes. Thus the reported 24% cost reduction is not an independently verified quality-adjusted total-cost advantage. ReTrace does not account for human build/review labor or longitudinal maintenance after actual SOP/tool changes. ActionEngine omits human setup and real-release maintenance; AutoRPA's estimate is task/model-specific and omits human labor and long-term maintenance; PACE excludes human effort, latency, device use, and program maintenance, and its guarantee does not ensure task correctness.

TraceCompiler compiles recurring tool traces into mostly deterministic workflows, preserves unresolved LLM decisions, and abstains when evidence is insufficient. It also explicitly reports no offline compilation cost, no workflow versioning/invalidation/contract monitoring, and no drift repair. DroidTool similarly assumes human-authored developer documentation and accessible application state, and does not evaluate tool upkeep after actual upstream changes. These distinctions are evidence about scope, not proof that another combined study does not exist.

## Phase 2 assessment: defensible question and contribution boundary

### 2026-11-22 correction: Akgül et al. direct maintenance study

Akgül et al.'s *When Agent Skills Go Stale* (arXiv:2611.22525 v1) is direct
counterevidence to a broad claim that environment-change maintenance and
reuse economics have not been jointly studied. Across four task settings, it
compares stale reuse, no skill, repair, rebuilding, and selective maintenance;
it reports task performance, execution turns/steps, regression-sensitive
validation, and token payback. This evidence requires narrowing the residual
candidate to human-inclusive ownership and consequential failures in
deployment-realistic operational workflows, with direct-agent and fixed-tool
comparators. Akgül et al. is benchmark evidence, not a production ownership
study; it does not measure human intervention time or incident severity. The
narrower intersection remains unverified, not novel by implication.

### 2026-11-22 correction: documentation maintenance and lifecycle survey

Masoero's *Mind the Gap* (arXiv:2611.23142 v1) reports deployed, feedback- and
drift-driven maintenance of agent-consumed documentation, with human approval
for every proposed change. This rules out broad novelty claims about deployed
agent maintenance, feedback loops, or drift repair. Its single-service shadow
deployment does not execute deterministic user-work tools, compare matched arms,
or count review/correction/merge time in total cost. Ge et al.'s lifecycle
survey (arXiv:2611.23260 v1; 355-paper main collection, 49 maintenance/evolution
contributions) similarly makes lifecycle framing alone untenable as a novelty
claim. The candidate must remain the narrow joint empirical question stated
below, and even that remains unverified in the bounded search.

### 2026-11-23 correction: generated-workflow admission and skill evolution

Mnemosyne (Chang and Geng, arXiv:2607.00269 v3) is direct systems prior art
for deterministic admission of AI-generated workflow proposals under
executable constraints and bounded reactive repair. It reports formal safety
properties relative to those constraints, benchmark and bounded-pilot results,
and runtime overhead. Consequently, neither deterministic validation nor
repair of generated workflows can be presented as an absent contribution.
Its guarantees remain constraint-relative and the record does not establish
the proposed matched operational user-work comparison or human-inclusive
construction/change/oversight cost.

Huang et al. (arXiv:2611.04456) empirically study skill evolution across
84,200 GitHub skills and 750,898 commits. Their repository mining observes
change patterns, not task-level success or repair labor, and is limited to
public, visible GitHub projects. Li's TMLR-accepted survey (arXiv:2607.10113)
covers 124 papers and an eight-stage lifecycle, and identifies trajectory-aware
evaluation as an open problem. Neither source measures matched operational
workflow outcomes or full human ownership cost. This leaves a possible
measurement distinction, not a novelty result; the study must compare directly
with both the lifecycle survey's reporting questions and dynamic-skill
evaluation work.

### 2026-11-22 targeted check: online GUI-skill evolution and adaptation cost

Hu, Liang, and Zhu's *From Interaction Traces to Persistent Skills*
(arXiv:2609.04869) is direct prior art for a versioned, persistent skill
library revised from desktop interaction traces and evaluator feedback. Its
configuration-matched empty-library comparison reports higher post-warm-up
scores in four observed OSWorld domains, but each condition/domain is one
longitudinal run; its GIMP analysis also shows revision churn, with an edited
task succeeding in only 2 of 35 iterations. It establishes online procedural-
skill evolution and longitudinal computer-use evaluation as existing work,
while not measuring lifecycle labor/cost or deterministic application-work
tools.

Yoon et al.'s MAGE (arXiv:2610.23012) studies adaptation of computer-use agents
to new software using manuals for execution-time plans and policy training.
For its reported UI-TARS-1.5 setup, it reports mean API spend of $37.83 and
46.62 GPU-hours across five applications. Computer-use adaptation resource
cost is therefore not unstudied. These measures are not a human-inclusive
ownership ledger across recurring operational changes, and MAGE adapts a GUI
policy rather than maintaining a persistent deterministic workflow artifact.

Together with AFTER and *When Agent Skills Go Stale*, these sources make it
untenable to frame procedural transfer, online skill evolution,
environment-change response, computer-use adaptation cost, or payback as
absent. The conditional candidate remains the joint comparison of verified
task outcomes, consequential failures, and human-inclusive ownership cost for
persistent deterministic user-work tools against direct-agent and
supplied/fixed automation under matched capabilities and observed changes.
This is a question to investigate, not a verified gap or priority claim.

### Decision

The broad concept is not novel: AI-designed executable tools, deterministic
workflow/CLI compilation, persistence and reuse, repair, validation, governance,
compute/token payback, and operational lifecycle evidence all have direct or
adjacent prior art in this bounded corpus. The previously proposed three
contributions should not be treated as three independent novelty claims. A
generic metric protocol or selection policy is especially weak: existing work
already studies payback, controlled environment change, repair, conformance,
regression, governance, human intervention, and modality choice.

The strongest defensible *research question*, not an established research gap,
is conditional and narrower: **under matched task outcomes and authorized
capabilities, how do AI-designed persistent deterministic tools change
human-inclusive ownership cost and failure severity over observed operational
changes, relative to direct agent execution and fixed/supplied automation?**
This formulation is worth investigating because the reviewed sources cover
important parts of that joint comparison but the present bounded search did
not verify a source measuring the whole combination. It is not evidence that
such a source does not exist, and novelty remains unverified.

### Established mechanisms versus unresolved lifecycle measurements

| Established in inspected prior work | Still unverified in this bounded review |
|---|---|
| Trace/session/intent-to-program or skill synthesis; deterministic and hybrid execution; persistent registries and reuse | Whether a distinct, reproducible study already measures the full joint comparison stated above |
| Build-time or failure-driven repair; selective maintenance under controlled changes; actual operational failure and demotion examples | Human-inclusive time/cost for construction, approval, real-change diagnosis, repair, regression review, rollout, and ongoing supervision, measured together under matched outcomes |
| Token/compute payback, task-cost comparisons, cost-aware compilation, GUI/API/CLI modality benchmarks | Longitudinal distribution of real change events and consequential failure severity, with independently auditable task success and all lifecycle labor/cost attributed to each condition |
| Artifact conformance, held-out verification, regression testing, audit traces, authorization and rollback mechanisms | Incremental value of agent-driven construction/maintenance over strong fixed/supplied-tool baselines when capabilities and channels are matched |

These are not claims that the mechanisms lack limitations or that the combined
measurements are absent from the literature. “Not verified in this review” is
the appropriate status.

### Contribution candidates and recommendation

1. **Primary, conditional:** a comparative empirical study of the joint
   ownership lifecycle above, only if a targeted search confirms its
   distinction and a feasible operational-change dataset or controlled
   longitudinal environment exists. The contribution would be the measured
   conditional effect and failure/cost boundary, not the architecture or a
   new checklist.
2. **Secondary, not independently novel:** a preregistered accounting and
   reporting procedure embedded in that study (labor, compute, waiting,
   approvals, regressions, severity, and uncertainty). Existing lifecycle and
   agent-evaluation frameworks already cover many components.
3. **Do not advance as a standalone contribution:** a policy selecting direct
   reasoning, synthesis, reuse, or repair. Cost-aware compilation and
   orchestration are established; a policy would need a distinct, testable
   benefit beyond those systems.

Recommendation: proceed to Phase 3 only as design work for a falsifiable
study, while Phase 2 search continues on the sources closest to generated
operational tools and their forward citations. A negative result, including no
net benefit after labor and change costs, is scientifically useful. Do not
claim “first,” “novel architecture,” or general superiority. If a primary
source is found that already covers the joint comparison, pivot to a narrower
replication, external-validity, or failure-boundary question rather than
renaming the same contribution.

### Phase 2 carry-forward threats to validity

The Phase 1 baseline has selective search/database coverage; incomplete
backward and forward citation chaining; a provisional, tie-sensitive closest-
five shortlist; and claim-level coverage limits across the 70-source corpus.
These limit confidence in both the shortlist and the apparent joint-measurement
boundary. Phase 2 targeted work should inspect references/citing work around
ReTrace, Progressive Crystallization, ActionEngine, AutoRPA, PACE, EvolveTool,
and the operational-RPA lifecycle studies, prioritizing direct primary sources
that report actual updates and labor. The source-coverage limitation must also
be a threat to validity in any paper or protocol derived from this review.

## Prior bounded assessment (retained below)

The breadth of conventional-automation lifecycle evidence is larger than the
previous version of this assessment stated. The USDA SNAP RPA evaluation
records recurring maintenance/monitoring costs and system-change modifications
with mixed state-level cost-benefit outcomes; Park et al. report a Jan 2021-Dec
2024 monitoring schedule while describing three years of alerts, with human
investigation of post-deployment alerts; and
Zubler et al. report qualitative maintenance burden and change-triggered bot
failure. Sawada et al. additionally mine human-authored maintenance of
agent-generated source files, although commits do not measure labor hours and
source code is not an operational work tool. These sources rule out claims
that lifecycle economics, real change-related maintenance, operational
monitoring, or maintenance of agent-generated artifacts are unstudied in
general. None compares persistent AI-designed task tools against matched
baselines while measuring actual application changes, outcomes, repair,
regression, governance, and human effort together. That combination remains a
search question only; the bounded sample does not establish novelty.

Agent-generated workflow studies now provide some direct change evidence, so
the residual question must be qualified further. Progressive Crystallization
reports one production playbook failure after a firmware output-format change;
it demoted the workflow to hybrid execution, then re-promoted after clean runs.
Its eight-month production trend is observational and has no matched control. Promotion requires human review of deterministic logic, but the paper does not itemize that labor. *When Agent Skills Go Stale* tests
controlled environment changes and selective maintenance, but studies skill
state and token payback rather than a production deterministic tool registry
with human-inclusive cost. ReTrace repairs from labeled training failures,
AutoRPA repairs during build-time verification, and ActionEngine reports
repairs to simulated web applications; none establishes full human labor and
cost across actual product updates. Therefore “no study evaluates reuse under
change” is too broad. The remaining search question is whether a matched
operational comparison jointly measures real change events, generated
deterministic work tools, task outcomes, and human-inclusive construction,
repair, regression, governance, and supervision costs. This intersection is
still unverified, not novel by default.

Voria et al.'s arXiv v1 report on Agent Context File maintenance is adjacent evidence that persistent agent artifacts and their evolution are being studied. It is a proposed repository-mining study with preliminary pipeline counts, not completed findings, and concerns coding-agent governance instructions rather than deployed operational tools. It does not measure task outcomes, repair effort, or ownership cost. The remaining candidate is now narrower even than operational-workflow task cost. Industrial GUI-test studies measure maintenance labor and ROI; update-testing work measures engineer effort across app versions; accounting RPA cases document end-to-end development, governance, staffing, system-change burden, and outcomes; ActionEngine persists repairs and estimates compute break-even; ReTrace compares reusable operational workflows with agent execution, reports task cost and an estimated payback, and repairs from labeled training failures; Progressive Crystallization reports an operational promotion/demotion lifecycle and platform cost trend. Malik’s companion arXiv:2606.09122 architecture report also describes runbook-derived persistent skills, deterministic execution, safety controls, and progressive autonomy in claimed production use. Its numerical performance claims are insufficiently documented for independent appraisal, so it strengthens architecture overlap but not causal or lifecycle-cost evidence. A possible distinct contribution would have to establish whether agent-generated reusable tools change human-inclusive ownership outcomes under actual application/SOP/tool changes, with matched task outcomes, regression/conformance, governance, and authorized reuse, beyond these lifecycle mechanisms. Whether this exact intersection is already covered remains unverified. A study that merely adds a benchmark, tests controlled mutations without operational change evidence, or reports token savings would be incremental unless it establishes distinct value beyond this prior work and EvolveTool-Bench, skill-staleness work, DroidTool, TraceCompiler, CLI-Anything, and ANIS.

Zhang et al. materially overlap the proposed *evaluation boundary*, even though they do not study AI-generated tools: their cases cover conventional RPA lifecycle, maintenance staffing, governance, real process/system changes, and post-adoption outcomes. The distinction is whether an AI-generated artifact changes those lifecycle results, not whether RPA lifecycles have previously been examined. Their mostly qualitative case evidence does not settle a matched quantitative comparison, but a new study must directly position itself against this work and cannot claim first lifecycle coverage. Ylä-Kujala et al. provide a peer-reviewed RPA investment-appraisal method and a single company business case that models internal labor, provider implementation/testing, licensing, hosting, bug-fixing, updates, substitution, and manual-work costs. Their approximately 120% ROI is sensitive to a preliminary, assumed two-year case; actual change events are not observed longitudinally. This further rules out novelty for labor-inclusive automation TCO methods generally. Schuppe, Eger, and Dinter's 2026 peer-reviewed workflow-generation study adds adjacent human-effort evidence: in an exploratory nine-workflow administrative study, human validation and manual master-data creation remain in the hybrid process, which reports one-third lower creation time with the Instruct model. This counters any claim that agentic workflow generation eliminates setup labor. Its small study does not measure persistent tools after actual changes or full lifecycle cost, so it neither closes nor validates the residual candidate. The agent-generated tool lifecycle under observed change remains an unverified, narrower question.

Dilhara et al.'s FSE 2024 *PyCraft* further cautions against broad novelty claims about LLM-assisted repair and validated changes to evolving software. It generates variants and tests, infers transformation rules, and reports accepted patches across external repositories. Human-authored tests/classification and maintainer review are part of that pipeline but their labor is not measured. This is relevant adjacent software-maintenance prior art; it does not study persistent operational user-work tools or their ownership costs and therefore does not resolve the narrower candidate.

Alégroth et al.'s industrial VGT study and Ngo et al.'s ATUA update-testing study directly contradict a broad “human maintenance/ROI has not been measured” claim. Their dependent artifact is a testing suite and their outcomes are test coverage/verification, not completion of user work by agent-generated tools. The distinction must be explicit; it is not grounds to dismiss their measured labor or ROI evidence.

Any future comparison must match outcomes and authorized capabilities, stratify API-accessible and UI-only tasks, include fixed automation and supplied-skill baselines, report uncertainty and failure severity, and count synthesis, execution, repair, regression, approval, and supervision. It should state falsifiers before evaluation. Phase 1 has not established novelty or feasibility.

## Counterevidence and limits

- Průcha, Matoušková, and Strnad (2026) provide a peer-reviewed comparison
  of a GUI computer-use agent with UiPath on three standardized workflows.
  They report slower execution for the tested agent and fewer successful runs
  on P2/P3, though the small-sample reliability differences were not
  statistically significant, alongside a preliminary single-developer
  development-time observation.
  This challenges any premise that repeated visual reasoning is necessarily
  inefficient in every dimension or that flexible UI interaction guarantees
  better execution. The study does not test generated persistent tools and
  explicitly omits a complete ownership-cost comparison; its sample and tools
  are narrow. It should inform baseline selection and falsification criteria,
  not be generalized to all agents or RPA systems.

- Wornow et al.'s PVLDB 2024 paper *Automating the Enterprise with
  Foundation Models* reports RPA setup and maintenance burdens from hospital
  and B2B case studies and proposes ECLAIR, a multimodal-FM GUI workflow system.
  ECLAIR's preliminary 30-task evaluation reaches 40% completion from
  documentation; it does not produce deterministic application tools or
  measure their full lifecycle economics. This is relevant enterprise baseline
  evidence, not a direct validation of ADAPT or a controlled cost comparison.

- Abhyankar et al.'s peer-reviewed *OSWorld-Human* study (MLSys 2026)
  directly measures Computer Use latency, cost, failures, and trajectory
  efficiency. In its profiled agents, most latency comes from model planning,
  reflection, and judging calls, and 16 evaluated agents use 2.7--4.3 times
  as many steps as human trajectories on OSWorld-Human. This supports the
  concern that current Computer Use can be slow, but narrows the causal story:
  visual I/O itself is not the dominant measured latency component in those
  profiles. It does not compare persistent AI-designed tools or include their
  lifecycle cost.
- Zhou et al.'s 2026 preprint *GUI vs. CLI* already provides a matched
  execution-layer benchmark of 440 tasks with identical goals, initial
  states, and final-state verifiers across screen-only GUI and skill-mediated
  CLI agents. It reports both pass rate and runtime. The native best GUI
  condition passes 59.1% versus 48.2% for the original-skill CLI, while the
  CLI runtime is lower (455.8 versus 188.1 seconds); these best conditions use
  different models. Verifier-guided CLI skill patching raises success to
  69.3% and lowers time to 162.6 seconds, but is explicitly an oracle-informed
  diagnostic upper bound. The existing skills are supplied before execution;
  their generation and maintenance are not counted. Thus a matched GUI/CLI
  benchmark and runtime comparison alone are not novel. The result also
  refutes a universal GUI-underperformance premise: skill coverage, interface
  semantics, task type, and model/harness affect both success and time.
- Park et al.'s 2026 arXiv preprint *System Optimizations for Cost-Efficient
  Agent Harnesses* directly measures recurring harness-side costs across 200
  software-engineering and retrieval tasks; its combined optimizations average
  a 0.77 cost ratio and 0.97 accuracy ratio. It studies optimization of fixed
  execution scaffolding, not AI-generated persistent application tools or
  their construction/maintenance costs. Naresh Jain's non-peer-reviewed
  practitioner report *Are Harnesses Worth the Cost?* measures 10 runs per
  condition on one greenfield service with a deterministic behavioral harness
  and independent acceptance evaluator. The harness raised GPT-6 Sol's
  estimated per-run cost about sevenfold without changing observed 10/10
  acceptance; GPT-6 Luna improved from 3/10 to 10/10. The report explicitly
  excludes harness authoring, review, maintenance, and failure repair labor.
  It is narrow, and guides/sensors are not isolated. These sources make the
  economic hypothesis model- and workflow-dependent and require reporting
  setup/maintenance separately from recurring execution cost; neither closes
  the AI-generated persistent-tool lifecycle question.
- Yang et al's 2026 arXiv preprint *CLI-Anything* is direct prior art for the
  central architecture. Its paper and official repository describe coding
  agents that inspect application backends, build stateful CLI harnesses with
  machine-readable state and deterministic feedback, validate real backend
  outputs with unit/end-to-end tests, generate agent-facing skills, and
  distribute harnesses. It reports system/case-study and ecosystem evidence,
  not controlled lifecycle economics: harness construction labor, maintenance
  after upstream changes, and break-even reuse volume are not jointly measured.
  However, the source includes regression tests for a live-game adapter, so
  validation or regression testing alone cannot be claimed as novel. The
  remaining empirical question would have to test lifecycle economics and
  reliability beyond this demonstrated system; its novelty remains unverified.
- MCPWorld (2025 arXiv preprint) evaluates GUI-only, MCP-only, and hybrid
  access on 201 white-box desktop tasks using one framework. Its preliminary
  success rates are 70.65%, 53.23%, and 75.12%, respectively; the authors
  attribute much of the MCP-only gap to incomplete API coverage. This
  challenges a blanket assumption that structured API access is sufficient
  or always superior. It does not evaluate generated persistent tools,
  runtime cost, or their lifecycle.

- LATM already directly evaluates reusable generated Python tools and
  amortized inference cost, weakening H1's broad framing.
- Voyager already maintains a growing executable skill library, uses
  feedback/errors and LLM self-verification to refine code, and evaluates
  reuse on novel tasks, weakening broad capability accumulation and
  self-improvement novelty.
- Software-repair counterevidence is now material. ASAP-Repair (APR24)
  targets API misuse in source code. BigBag (2026 preprint) generates
  executable, reusable API-level AST transformations for dependency breaking
  updates and reports cross-project transfer. DepRepair (2026 preprint)
  evaluates LLM repair of dependency updates using upstream evidence and
  consumer test oracles. These works mean agentic repair, API-change
  adaptation, and reusable repair artifacts cannot be claimed as absent.
  Their evaluated objects are source-code dependency changes, not persistent
  user-facing workflow tools or browser/UI drift; whether the fuller
  operational lifecycle has been studied remains unverified.
- Full texts strengthen the repair counterevidence: BigBag separately
  re-applies candidate transformations and builds the seed client before
  testing transfer to 129 verified transfer targets across 16 qualifying
  updates. Its agent generation loop itself can stop without external
  confirmation, which makes the separate verification stage important.
  DepRepair's 95-case benchmark uses Docker consumer-test oracles and
  structures upstream evidence for a single-call code patch; it does not
  produce a persistent reusable tool. Both are 2026 arXiv preprints in the
  versions inspected.
- SWE-agent (NeurIPS 2024) is relevant for agents operating software
  interfaces and repairing repository issues. OSWorld (NeurIPS 2024) adds
  369 reproducible real-computer tasks, including cross-application
  workflows. They provide computer-use and benchmark counterevidence, but
  neither evaluates persistent deterministic workflow-tool generation.
- WebArena establishes reproducible, long-horizon browser-task evaluation and
  explicitly points to memory for reusing successful strategies as future
  work. This weakens any claim that ADAPT uniquely recognizes workflow reuse
  as an evaluation need. Its self-hosted environment avoids live-service
  drift and it does not evaluate persistent generated tools or lifecycle
  economics.
- BrowserGym/AgentLab establish reusable cross-benchmark evaluation
  infrastructure and report agent run costs, but do not measure tool
  construction, maintenance, repair, or human supervision as lifecycle costs.
  ADAPT cannot claim the general need for multi-benchmark evaluation as novel.
- SkillCraft directly evaluates agents composing code-based skills from atomic
  tools, validating and caching them, then reusing them across tasks. Its
  benchmark reports token and cost reductions (up to 79% and 75%, respectively,
  for GPT-5.2 in a success-matched comparison). This is direct counterevidence
  to novelty for generated executable skills, persistent reuse, and efficiency
  evaluation. Its inspected setup does not cover controlled environment
  changes, deployment gates, human approval, or full lifecycle cost, although
  failed executions can trigger renewed exploration and skill reconstruction.
- SkillRevise (Findings of EMNLP 2026) adds execution-grounded, verifier-guided
  revision of initially authored procedural skills under a bounded budget.
  Its paper cites SkillCraft, providing a verified forward-citation route and
  confirming continued work on reusable skill refinement. Its target remains
  LLM-guiding procedural artifacts, not deterministic application tools or
  full lifecycle ownership cost.
- AFTER evaluates procedural-skill evolution and transfer across enterprise
  tasks and roles, while SPEM stores successful skill compositions and
  evaluates reuse efficiency. Cost-aware skill rewriting and a study of
  skill-induced failures further show quality/cost trade-offs and possible
  functional or efficiency regressions. These challenge claims that cumulative
  skill reuse is new or uniformly beneficial, but their objects and metrics do
  not match deterministic workflow-tool maintenance.
- The November 2026 preprint *When Agent Skills Go Stale* directly evaluates
  reuse across controlled software/configuration, form-field, API-endpoint,
  and environment changes. It proposes selective maintenance that checks,
  repairs, validates, and rebuilds retained skills, and estimates token-cost
  payback after 21--42 subsequent uses in its tax-form conditions. This
  invalidates any broad claim that mutation-aware skill maintenance or a
  skill-level break-even calculation is unstudied. It does not account for
  skill construction in its base execution cost, human oversight, or a
  production registry of deterministic workflow software.
- EvolveTool-Bench, accepted at a KDD 2026 workshop according to its arXiv
  record, measures generated-library conformance, correct and incorrect
  reuse, composition, regression, and audit traces. Its limited pilot reports
  severe conformance failures in the tested protocols. This is substantial
  counterevidence to a novel benchmark contribution centered on generated
  tool validation and regression alone; its current verifier coverage and
  empirical scale remain limited.
- The record formerly labeled ProcMEM is arXiv:2602.01869, retitled
  *Skill-Pro* in v3 and published in ICML 2026 (confirmed in PMLR). Its
  verified, maintained, reusable procedural skills and cross-task/cross-agent
  evaluations strengthen the counterevidence against novel procedural-memory
  evolution. However, primitive actions remain LLM-generated, so this does
  not establish deterministic workflow-tool execution or lifecycle governance.
- The original WebArena result (14.41% GPT-4 task success) shows that
  long-horizon web tasks can be difficult for direct agents in that setup; it
  does not show that deterministic tools improve success or cost.
- This search is exploratory and selective. Absence from these sources is not
  evidence of absence across the literature. Permission-controlled automation and API evolution now have adjacent primary
  source evidence (FAVA, AuthorizationBench, and deprecated-API completion
  work); broader coverage and forward citation chaining remain incomplete.

## Status

The bounded search materially weakens the broad novelty claim: LATM,
SkillCraft, Voyager, and Skill-Pro cover several combinations of generated
code tools, reusable executable skills, skill evolution, verification, and
efficiency or transfer evaluation. Akgül et al.'s *When Agent Skills Go Stale* directly evaluates controlled
environment changes, selective repair/rebuilding, task outcomes, execution
cost, and token payback; EvolveTool-Bench covers conformance, reuse, and
regression evaluation. Human-inclusive operational ownership and incident
severity are not measured by Akgül et al.
CLI-Anything directly implements the broad agent-built persistent deterministic
interface architecture, backend validation, skill generation, and distribution.
ANIS further synthesizes persistent agent-native interfaces and verified
goal-level commands; the broad architecture is not a defensible novelty claim.
DMI further establishes a fixed deterministic UI-interaction layer with setup costs; Chundru's *Agentic Compilation* further establishes one-shot compilation of
intent and DOM into deterministic reusable browser workflows with amortized
inference cost, so those mechanisms alone are also not novel.
*OSWorld-Human* confirms that Computer Use latency and excess-step efficiency
are already directly studied, while *GUI vs. CLI* directly benchmarks matched
GUI and skill-mediated CLI execution and reports runtime. MCPWorld adds
API/GUI/hybrid counterevidence. Consequently, a generic matched-modality
benchmark or claim that a programmatic channel is always faster is not a
defensible novelty candidate. The residual lifecycle question must isolate
agent-driven construction and maintenance cost of persistent tools, hold the
fixed execution harness constant, include independent feedback-harness setup
and upkeep, and compare against supplied-skill baselines. The new harness-cost
studies show that per-run benefits vary with model and task; they do not
establish the missing combined boundary as novel.
Phase 1 remains incomplete because authoritative forward citation chaining,
claim-level verification across the full source set, and the joint
construction-to-oversight cost boundary remain unresolved. One metadata partial remains for the deprecated-API author transliteration; bounded
API-evolution/authorization coverage also needs follow-up.
Schuppe et al.'s peer-reviewed 2026 workflow-generation study further adds
human setup-effort evidence: its small administrative-workflow evaluation
retains human validation and manual master-data creation, so setup labor cannot
be assumed away. It does not evaluate post-deployment tool maintenance.
The current six-dimension rubric has 29 candidates, including FlashScript and SKILL-DISCO at 9/12 each. The existing top tie and cutoff sets remain unchanged. ActionEngine, AutoRPA,
DroidTool, and Progressive Crystallization tie for the highest score (11/12);
ReTrace joins TraceCompiler and SkillCraft at 10. The equal-weight cutoff is
10, with seven candidates at or above it; the reuse-weighted cutoff is 12,
with seven candidates. The maintenance-weighted cutoff is 11, with eight
candidates. All five-place
shortlists are tie-sensitive at the cutoff. The tie-aware shortlist is
qualitative and source-bounded; see `closest_work_rubric.md` for scores and
candidates.
EvolveTool-Bench's proposed post-deployment audit trace strengthens monitoring
prior art but is not a measurement of lifecycle cost. The ordinal scores are a qualitative sorting
aid, not a definitive ranking.
BigBag and DepRepair remain important H4 counterevidence for source-code
dependency repair but are less close to operational user-workflow tools. Up to
three contribution candidates are: (1) a joint lifecycle-cost and reliability
evaluation of deterministic workflow software covering creation, execution,
environment change, conformance/regression, governance, and human labor; (2)
a measurement protocol for generated-tool validation, repair, governance, and
lifecycle accounting; and (3) a conditional policy for choosing direct
reasoning, tool synthesis, reuse, or repair. Candidate (1) remains provisional
and may overlap unreviewed work; no novelty or feasibility finding is
established. Continue Phase 1 and do not implement.


Huynh and Lindgren's 2026 systematic review of conventional RPA further synthesizes implementation challenges, post-implementation roles, and governance as established organizational concerns. It is review-level RPA evidence rather than a generated-tool lifecycle evaluation, so it reinforces the boundary without resolving the residual candidate.


Bilal et al.'s structured 2026 arXiv review of agentic NetOps/AIOps proposes workflow-level metrics for tool cost, latency, rollback, drift robustness, and human intervention, and reports no reviewed study primarily focused on longitudinal human factors in operational LLM agents. This weakens a contribution framed as a generic evaluation or metrics protocol. It is a review synthesis, not a validated human-inclusive TCO method, and does not study persistent deterministic tools for general user work. The inspected v4 does not cite Progressive Crystallization. Only the October 2026 preprint is counted; the journal citation displayed in its HTML is dated February 2027 and is not treated as published at this review date \citep{bilal2026agenticnetopsaiops}.


Xi's *Persona--Execution Separation* (arXiv:2608.27427 v2) is a verified
forward citation from Progressive Crystallization, but cites it only as a
temporal workflow-lifecycle comparator and distinguishes it from PES's trust-
domain placement. PES reports a development/pilot governance mechanism check
and controlled replication, not independent measurement of crystallization's
production cost or safety outcomes. Its own paper includes a runnable source
harness in supplementary material, so it should not be described as lacking
public implementation artifacts; the proprietary pilot data and identifying
ADRs are not shareable. This is adjacent governance evidence, not coverage of
the generated-tool ownership-cost question \citep{xi2026personaexecution}.


Lee's 2026 UI-test-repair preprint adds adjacent reliability counterevidence: nominal convergence can include semantic regression, and repair success must be checked against intended behavior. Its single anonymized test-automation case is not persistent user-work tool research and does not count human review effort or total cost. Its mean-iteration value is inconsistent across source views: the arXiv HTML full-text abstract says 4.4, while the arXiv abstract record, evaluation table, and conclusion say 3.4; the review does not use the mean. This strengthens measurement requirements but does not change the conditional, unverified lifecycle-cost boundary \citep{lee2026autonomoustestrepair}.
