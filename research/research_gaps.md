# Research Gaps (Phase 2 assessment; conditional and unverified)

## Reviewer update: direct skill-maintenance counterevidence (2026-11-22)

Akgül et al., *When Agent Skills Go Stale: Runtime Behavior and Selective
Maintenance in Evolving Environments* (arXiv:2611.22525 v1, submitted
2026-11-17), is direct counterevidence to the existing residual question's
breadth. Its primary paper compares no skill, stale-skill reuse, repair,
rebuilding, and selective maintenance across TB-2, synthetic IRS forms,
AppWorld, and ScienceWorld. It evaluates 38 TB-2 task-change pairs, later
revisions of five tax-form families, 51 AppWorld tasks, and 41 ScienceWorld
variations. The method replays checks from successful executions, verifies
observed conflicts, repairs affected skill content, validates candidate
updates, and rebuilds when local repair fails. It reports accuracy and
execution-cost effects and estimates token payback for maintenance.

The results are mixed by environment, model, and skill style; performance and
execution cost must be reported together. For instance, Table 14 reports
selective maintenance for Opus/procedural TB-2 with -0.9 percentage points in
performance and +26.4% cost reduction, while Haiku/procedural IRS has +75.3
points in accuracy and 46.7% cost reduction. These are benchmark-specific
effects, not a uniform guarantee. Its token accounting excludes human labor;
the paper does not measure deployment ownership, intervention time, incident
severity, or a matched comparison with ordinary GUI agents and fixed RPA in
production workflows. It is a preprint with no peer-reviewed venue verified.

This source defeats any claim that selective skill repair after environment
changes, held-out task evaluation, combined performance/cost measurement, or
token amortization is unstudied. It also requires direct comparison in any
future study. The residual study question is narrowed to whether and when
agent-designed operational workflow tools change *human-inclusive* ownership
cost and consequential failure outcomes under deployment-realistic updates,
compared with matched direct-agent and fixed-tool alternatives. Even that
intersection is only unverified in this bounded review; no novelty claim is
established. All four Phase 1 coverage risks remain active.

Primary source inspected: arXiv record https://arxiv.org/abs/2611.22525 and
complete paper https://borowiecki.dev/pdf/2611.22525, especially Appendix A
for task/version design, Appendix D for verification and repair, and Section E
for maintenance outcomes and token amortization.

This document records an evidence-based Phase 2 assessment, not established
gaps. The bounded Phase 1 corpus is coherent but selective; it does not support
novelty claims. Phase 2 has begun by separating established mechanisms from a
potentially under-measured joint lifecycle comparison.

Malik's companion architecture report, *Autonomous Incident Resolution at
Hyperscale* (arXiv:2606.09122 v1), further narrows any broad architectural
claim. It describes runbook-derived persistent skills, deterministic
execution, verification, governed authorization/rollback, and progressive
trust in production network operations. Its quantitative performance claims
are not independently auditable from the disclosed methods and data; it does
not report human-inclusive ownership costs. Thus it is architecture
counterevidence, not reliable cost-effectiveness evidence and not proof that
the residual lifecycle question is novel.

## 2026-11-22 correction: deployed documentation maintenance and lifecycle survey

Masoero's *Mind the Gap* (arXiv:2611.23142 v1) reports a 43-day shadow-mode
deployment of a five-agent documentation-maintenance system on one service. It
uses human-agent answer differences and code/documentation drift to surface gaps,
then proposes documentation repairs for human review. This directly defeats a
broad claim that deployed agent maintenance, feedback-driven repair, or real
code/documentation drift response is absent. Its five-minute drafting estimate
excludes human inspection, correction, and merge effort; net labor savings remain
open. The system maintains documentation rather than deterministic operational
user-work tools, and it provides no matched execution arms or full ownership-cost
accounting.

Ge et al.'s lifecycle-oriented survey (arXiv:2611.23260 v1) synthesizes a main
collection of 355 papers, including 49 on maintenance/evolution. Consequently,
neither a generic lifecycle framing nor agent lifecycle taxonomy is novel by
itself. The survey does not answer the narrower matched, human-inclusive
ownership-cost question for persistent deterministic user-work tools. These
findings further narrow the residual question, which remains unverified rather
than novel; they do not establish absence from the literature.

Li's TMLR-accepted survey (arXiv:2607.10113) synthesizes 124 papers and an
eight-stage dynamic-skill lifecycle, so neither lifecycle taxonomy nor generic
skill-record vocabulary is a credible standalone contribution. It identifies
trajectory-aware lifecycle evaluation as an open problem. Huang et al.'s
empirical GitHub study (arXiv:2611.04456) analyzes 84,200 skills and 750,898
commits; its repository change patterns are not controlled workflow outcomes
or human labor measures, and its public/visible project selection constrains
generalization. These works require direct comparison with the proposed
dynamic outcome and labor measurements.

More directly, Mnemosyne (Chang and Geng, arXiv:2607.00269 v3) deterministically
admits AI-generated workflow proposals under executable constraints and
performs bounded reactive repair whose output must pass admission. This is
substantial overlap with deterministic validation and repair of generated
workflows. Its safety guarantees are relative to declared constraints, and its
reported system evaluation does not establish ADAPT's proposed matched
user-work comparison or human-inclusive construction/change/oversight costs.
The concept of deterministic tools for AI is not itself the candidate gap.

## Candidate gap to investigate

The current evidence also requires a broader counterevidence boundary.
Conventional RPA field work already includes startup and recurring maintenance
costs, human investigation after operational failures, and modifications after
underlying system changes. The USDA SNAP evaluation reports mixed state-level
cost-benefit results; a hospital RPA monitoring deployment ran on a stated Jan 2021-Dec 2024 schedule
and reported hundreds of alerts investigated by engineers/managers; qualitative
RPA interviews report change-triggered failures and perceived maintenance
burden. A separate mining study examines maintenance of AI-generated source
files and finds most observed changes are human-authored, but it does not
measure labor time and is not about operational tools. Accordingly, lifecycle
economics, observed changes, human involvement, and agent-artifact maintenance
are not new topics. The candidate question must be limited to whether
agent-designed, persistent user-work tools alter those outcomes under matched
capabilities and task results; whether that intersection is already studied
remains unverified.

## Newly verified direct counterevidence (2026-11-22)

Sabouri et al.'s *FlashScript* (arXiv:2610.33876 v1) compiles successful agent sessions into parameterized neuro-symbolic programs, leaves scoped model calls for semantic judgment, and reports consistent repeated calls with lower token use and runtime on WorkBench. A separate coding agent writes the evaluated programs from selected trajectories and instructions, and that construction effort is excluded from per-run comparisons. *SKILL-DISCO* (arXiv:2606.26669 v1) distills parameterized control-flow subgraphs and compiles executable/verifiable skills for FSM-defined scenarios. These sources invalidate broad novelty claims for session-to-program synthesis, localized model judgment, and reusable executable skill compilation. Their benchmark-specific efficiency evidence does not include authoring labor, real upstream changes, or complete ownership costs. Thus the residual lifecycle question stays conditional and unverified.


Malik's companion *Autonomous Incident Resolution at Hyperscale* (arXiv:2606.09122 v1) also describes runbook-derived persistent skills, deterministic execution, verification, authorization/rollback, and progressive trust in production network operations. Its quantitative performance claims are not independently auditable from the disclosed methods and data and it reports no human-inclusive ownership costs. It is architectural counterevidence, not reliable cost-effectiveness evidence or proof that the residual lifecycle question is novel.

Malik's *Progressive Crystallization* (arXiv:2607.07052 v1) further narrows the candidate: it captures successful agent traces into reusable playbooks, promotes them to hybrid/deterministic execution using repeated-run evidence and acceptance tests, and demotes on failures or regression. A single eight-month production cloud-networking deployment reports the deterministic share rising to about 45% and per-incident agent cost falling by over 70% while volume doubled. The full paper also describes one production playbook that failed after a firmware update changed command output, was demoted to hybrid execution, and later re-promoted after clean runs. This is direct evidence that an agent-derived deterministic workflow was observed through an actual operational change. The uncontrolled single-system trend, one change example, required but unquantified human review, and absence of labor decomposition do not establish matched full-ownership cost or causal savings. The residual question must distinguish a new study by an explicit, defensible comparison or measurement, not by claiming no actual-change evidence exists.

AutoRPA (ICML 2026) directly generates and repairs reusable GUI automation from ReAct traces and estimates construction-token payback at about four deployed tasks. This means both generated RPA and a basic build/run token break-even analysis are already prior art; ADAPT must not claim either in isolation. The estimate omits human labor and future maintenance under real GUI updates. TraceCompiler (arXiv:2608.02680) directly compiles noisy traces into mostly deterministic workflows, preserves residual LLM decisions, and abstains in underdetermined cases. It explicitly does not measure offline compilation cost and lacks workflow versioning, invalidation, contract monitoring, or drift repair. ReTrace (arXiv:2611.14492 v1) adds direct prior art for SOP/trace-derived planner-free workflows, labeled-failure repair, production-platform task-cost comparison, and estimated payback. Its roughly 75-run enterprise payback applies the $2.32 tau-squared Bench construction estimate to a $0.031 internal per-task saving; the authors say enterprise construction uses a more expensive model, so actual break-even is unknown. Its internal task-cost comparison reports lower median but higher mean latency, while platform completion labels are contradicted by some tool outcomes and missing outcome records; therefore cost should not be interpreted without independent task-success validation and latency-distribution reporting. It does not count human construction/review or maintenance after actual SOP/tool changes. A human-inclusive lifecycle under actual operational changes may remain worth investigating, but the bounded search cannot establish its novelty.

DroidTool (arXiv:2609.06792) generates Python tools over Android app state, verifies them with relational tests, repairs failures, and registers passing tools for agent use. PhoneCLI (arXiv:2609.35671) compiles mobile GUI navigation into deterministic reusable commands with VLM fallback. PACE (arXiv:2610.02932) measures successful/failed compilation costs, payback, and compile decisions under unknown reuse and GUI drift. These sources substantially weaken novelty claims for generated persistent tools, deterministic UI commands, test-and-repair loops, zero-model execution, payback measurement, and drift-aware compilation.

The boundary in these papers must remain explicit. DroidTool uses human-authored developer documents and accessible app state but does not measure the effort or actual upstream-update maintenance. PhoneCLI compiles navigation rather than complete business workflows and does not evaluate longitudinal update repair or ownership cost. PACE excludes human effort, latency, device use, and program-maintenance effort; its live GUI study does not evaluate the full online algorithm, and its cost guarantee does not guarantee task correctness. These omissions are not proof that the joint lifecycle question is novel. Search coverage remains incomplete and the remaining candidate may be incremental.


Prior work covers LLM-generated reusable tools with amortized inference cost
(LATM), cumulative executable skills with iterative refinement (Voyager), and
executable skill composition, validation, persistence, reuse, and efficiency
evaluation (SkillCraft). AFTER and SPEM add procedural-skill transfer and
accumulated compositions; Skill-Pro (initially titled ProcMEM) learns,
verifies, evolves, and prunes reusable procedural skills and evaluates
cross-task and cross-agent transfer. Cost-aware skill rewriting and
skill-induced-failure research show that reuse has quality, reliability, and
efficiency trade-offs.

CLI-Anything (Yang et al., 2026) directly builds persistent deterministic
command interfaces for existing software through coding-agent harness generation,
backend validation, generated skills, and distribution. It defeats any broad
claim that this architecture itself is missing. Its paper does not jointly
measure construction labor, maintenance after upstream changes, and break-even
reuse economics, but that unmeasured combination is only a search question,
not evidence of a gap. ReTrace adds direct operational task-cost and payback
evidence; human-inclusive setup/review and post-change maintenance remain the
unverified boundary.

Akgül et al. (2026) directly study skill reuse under controlled environment
changes, selective repair and validation, and token-cost payback. Kaliyev and
Maryanskyy (2026) evaluate generated-tool conformance, reuse, composition,
regression, and audit traces in EvolveTool-Bench; their paper explicitly
positions the trace schema for post-deployment monitoring. Therefore, broad
claims that environment-change maintenance, lifecycle payback, or artifact-
level benchmark/audit measurement is missing are contradicted by inspected
primary work. EvolveTool does not measure construction and maintenance labor
or tool ownership cost, and its pilot does not evaluate autonomous repair after
real upstream changes.

Voria et al.'s arXiv v1 report proposes mining repository-level Agent Context File evolution and agent-generated code quality. This makes agent-artifact maintenance an active topic, but the source is a study design with preliminary pipeline counts rather than completed findings; it concerns coding instructions rather than operational tools and does not measure task success, maintenance labor, or lifecycle economics.

The harness-cost literature now adds two relevant but non-equivalent checks.
Park et al. (2026) optimize recurring costs in off-the-shelf agent harnesses;
Jain's 2026 practitioner experiment measures deterministic feedback during
software construction and per-run costs. Jain explicitly excludes the labor of
creating and maintaining the harness, and reports that harness value differs
between the tested models. Thus the remaining question must distinguish a fixed
execution harness from the application-specific tools being generated, include
all setup and maintenance labor, and test conditional benefits across models
and workflows. Neither study measures the complete persistent-tool lifecycle.

The remaining search question is narrower: whether a joint study of
deterministic, operational workflow software accounts for its construction,
execution, environment changes, repair, held-out conformance and regression,
deployment governance, and human labor. Existing work covers these components
separately or partially, and EvolveTool already covers generated-tool
conformance, regression, reuse, and an audit schema intended for post-deployment
monitoring. Průcha et al. (2026) compare GUI-agent and RPA execution on standardized
workflows and explicitly omit total ownership costs. Wornow et al. (PVLDB 2024)
report enterprise RPA setup and maintenance burdens and propose ECLAIR, a
multimodal-FM workflow alternative, but do not measure ECLAIR lifecycle costs
or generate deterministic tools. Their result also
warns against assuming a visual agent will outperform fixed automation in
speed or reliability. Together with the separate cost and maintenance studies
above, this makes the remaining question a precise intersection to search,
not a claimed literature gap. This is a candidate for further searching, not an established gap; the
apparent combination may be incremental or covered by sources not found in
this bounded search.

Newly inspected ReTrace evidence further narrows this candidate: ReTrace distills
SOPs and agent runs into planner-free operational workflows, compares task
completion/cost on 79 production-platform procedures, repairs from labeled
training failures on public benchmarks, and estimates an approximately 75-run
break-even. Thus generated operational workflows, runtime cost comparison,
repair, and payback are also prior art together in one system. ReTrace does not
measure human construction/review labor or longitudinal maintenance after
actual SOP/tool changes; its enterprise break-even transfers a construction
cost measured on a public benchmark, and its internal procedure/platform is
not identified. The residual question is therefore about incremental evidence
for human-inclusive lifecycle effects under actual change, not a missing
workflow-cost comparison. This boundary remains unverified and is not a claim
of novelty.

DMI (EuroSys 2026) demonstrates a deterministic, accessibility-based UI
intermediary with measured reductions in successful-run interaction count and
time, while explicitly reporting <3 hours automated and about 1.5 person-days
manual modeling per application. It does not require application APIs or
synthesize a persistent workflow-tool library. Its setup and version-specific
model are relevant omitted lifecycle costs; it does not measure future update
repair or ownership break-even.

*A Decade in a Day* (arXiv:2610.15765) adds direct evidence for synthesizing persistent agent-facing desktop interfaces, verified atomic operations, artifact readback, and composed goal-level commands. It reports 17.1–36.4 hours of interface-generation wall time and lower runtime token use, but not decomposed labor, break-even economics, or post-deployment maintenance after real upstream updates. The broad architecture and synthesis claim therefore have additional direct prior art; only the combined ownership-lifecycle boundary remains a candidate, unverified question.

Chundru's *Agentic Compilation* (arXiv:2604.09718 v2) is a particularly close
counterexample to novelty for deterministic workflow compilation and
inference-cost amortization. It reports a small internal evaluation using
proprietary DOMs, models repeated-run inference cost, and describes lazy
selector healing. It does not count compilation or human patch labor, measure
longitudinal UI-change rates, or evaluate complete ownership cost, permissions,
and regression after upstream changes. Only this joint lifecycle measurement
remains a candidate gap, and its novelty is unverified.

The modality and efficiency portion is now directly covered by additional
primary evidence. *OSWorld-Human* (MLSys 2026) profiles Computer Use latency
and excess steps, finding that model planning/reflection/judging calls account
for most profiled latency and that evaluated agents take 2.7--4.3 times as
many steps as human trajectories. *GUI vs. CLI* (2026 preprint) compares
matched goals, states, and final-state verifiers for screen-only GUI and
pre-existing CLI-Anything skill agents on 440 tasks, reporting both success
and runtime. MCPWorld compares GUI-only, MCP-only, and hybrid conditions on
201 tasks. These works mean that neither a generic GUI-versus-programmatic
benchmark nor the claim that programmatic access is always faster or better
is a gap. They do not account for an agent autonomously creating and
maintaining the skill/tool layer and amortizing that work over repeated
eligible uses. Whether that lifecycle boundary is novel remains unverified;
it is a narrower candidate requiring direct comparison with these baselines.

Agentic Compilation also directly covers deterministic browser-workflow
compilation and inference-cost amortization. This further narrows any
candidate contribution to measured end-to-end lifecycle economics under
changes and oversight; the inspected preprint does not provide that joint
accounting, but the search is incomplete and no novelty claim follows.

## Evidence still required

- Compare primary work on web navigation agents and persistent procedural or
  skill memory. WebArena, BrowserGym, SkillCraft, AFTER, SPEM, and Skill-Pro provide
  relevant but non-equivalent benchmark and memory coverage.
- Compare automated program repair and self-healing systems that handle API,
  UI, or environment changes. Existing evidence includes ASAP-Repair, BigBag,
  and DepRepair; these challenge broad repair and API-change novelty claims.
- Broaden the bounded check of agent tool-generation and API-integration work
  for overlapping validation, permission, rollback, and human-approval
  mechanisms. FAVA and AuthorizationBench establish substantial adjacent
  authorization prior art; the deprecated-API study adds code-generation/API
  evolution evidence.
- Verify whether any primary study jointly measures construction, repair,
  execution, failures/conformance, and human oversight for deterministic
  operational workflow software. The skill-staleness study covers changes,
  repair, validation, and token payback, but separates maintenance cost and
  does not count human oversight; EvolveTool-Bench covers artifact conformance
  and regression, but not full lifecycle economics.
- Complete backward and forward citation chaining for LATM, SkillCraft,
  Voyager, and AFTER using authoritative scholarly records; bounded OpenAlex
  and Semantic Scholar access attempts yielded no verified citing papers. Apply
  an explicit ADAPT mechanism rubric to the closest set.
- Compare the new GUI/CLI and API/GUI/hybrid results against generated-tool
  approaches. Separate interface execution speed from the unmeasured costs of
  autonomously building, verifying, and maintaining the skill layer.
- Reassess whether any remaining candidate is a genuine gap, an integration
  of known mechanisms, or only a useful engineering evaluation.

## Current status

Unresolved. The broad architecture is established by CLI-Anything, ANIS,
DroidTool, AutoRPA, TraceCompiler, and other generated-tool/skill work. Basic
token payback is established by LATM, AutoRPA, PACE, ReTrace, and skill-staleness
research. Change repair, conformance, regression, deterministic UI execution,
and modality comparisons also have substantial prior art. The remaining
search question is whether a joint evaluation of operational workflow-tool
ownership accounts for human setup/review, reuse, real upstream changes,
repair/regression, governance, outcomes, and total cost. GUI-test studies
already measure maintenance labor and ROI, and update-testing studies measure
human effort across application versions. ActionEngine adds persistent repair
plus compute break-even, and accounting RPA case studies cover end-to-end
deployment, governance, staffing, system changes, and post-adoption outcomes.
The narrower unresolved question is whether any
evaluation measures AI-generated reusable tools for user work under actual
upstream application changes while jointly accounting for matched outcomes,
construction/supervision, repair/regression, governance, and total ownership
cost. This remains unverified and may be incremental; lifecycle framing itself
is not new. Citation chaining and claim-level verification remain incomplete.
At the time of this earlier note, the package had 61 data records (60 Verified, one Partial); citation chaining and claim-level verification remain incomplete.

## Latest counterevidence and status

Adjacent prior art: Alégroth et al. (2016) measured visual GUI test-script
maintenance and modeled ROI using Siemens/Saab industrial evidence; ATUA (Ngo
et al., 2022) measured update-testing effort over 72 versions of nine apps and
reported 32.6--33.8% less human effort than the next-best testing method.
Neither studies agent-generated work-task tools. These works make any broad
claim that automation maintenance labor or ROI is unmeasured untenable.

Ylä-Kujala et al. (Business Process Management Journal 2023) provide a peer-reviewed, discounted lifecycle investment-appraisal method applied to seven RPA processes at one company. Their model includes internal labor, provider implementation and testing, licensing, hosting, bug fixes, updates, substitution, and manual-work costs; the worked case estimates roughly EUR 270,000 cumulative present value and 120% ROI over an assumed two-year horizon. The authors describe the grounding as preliminary, note assumption sensitivity, and call for longitudinal work on how process revisions and time affect benefits. This means labor-inclusive lifecycle appraisal is established prior art for conventional RPA, but does not answer the agent-generated-tool question or measure actual-change repair.

Schuppe et al. (HMD 2026) also measure creation time for agent-generated administrative workflows and retain human functional review and manual master-data setup in their hybrid workflow. Their nine-workflow exploratory result is relevant setup-effort counterevidence, but it does not examine persistent tool reuse, real post-deployment changes, repair/regression, or total ownership cost.

Zhang et al. (Accounting Horizons 2023) add a peer-reviewed end-to-end
organizational RPA study. Their case work covers process selection through
post-deployment operation, governance, security, workforce, maintenance under
process/system change, and mixed outcome evidence. One mature finance program
had 67 bots and eight FTE assigned to bot management. The study is not a
controlled numeric per-bot lifecycle-cost comparison and does not study
AI-generated tools, but it directly precludes claiming lifecycle maintenance
and governance as a new research object.

Dilhara et al.'s FSE 2024 PyCraft paper is adjacent software-maintenance
counterevidence: it generates and tests LLM-derived code-change variants,
applies inferred reusable transformations across 200 Python projects, and
reports 72 of 86 proposed instances accepted/merged. Its process includes
manual test/oracle work and maintainer review, but does not measure that labor.
It concerns source-code evolution rather than deployed work-task tools, so it
does not establish the remaining lifecycle-cost intersection.

ReTrace further reports operational workflow completion/cost, repair from
labeled training failures, and estimated payback; its enterprise payback
transfers the build-cost input from a public benchmark and does not include
human authoring/review or actual-change maintenance. ActionEngine
(arXiv:2602.20502) already provides persistent application-level
state-machine memory, deterministic compilation/execution, repairs committed
for reuse, and estimated compute break-even. Its Patcher is disabled in the
reported held-out evaluation, which uses WebArena replicas rather than actual
upstream releases; human setup and maintenance labor are not counted.
AutoRPA (ICML 2026) already provides generated GUI workflows, iterative
verification/repair, and approximate token-level payback. PACE adds a formal
compile-timing policy under failed attempts and GUI drift. TraceCompiler adds
trace-derived mostly deterministic workflows and explicit abstention while
acknowledging missing build-cost and drift-lifecycle evaluation. These sources
mean no contribution can be framed as “first workflow compilation,” “first
tool repair,” or “first payback study.” A matched human-inclusive ownership-cost evaluation for AI-generated user-work
tools across actual product changes remains only a candidate search direction. At the time of this earlier note, the set had 61 records (60 Verified, one Partial); coverage and citation
chaining are incomplete, so no novelty claim follows.


Progressive Crystallization further rules out a novelty claim for agent-trace promotion into deterministic operations, regression demotion, or production cost reduction in general. Its one-platform observational result does not report labor or matched full ownership cost and is not causal evidence. That narrower distinction still does not demonstrate novelty.


Xi's *Persona--Execution Separation* provides one verified forward citation
from Progressive Crystallization, using it as a temporal-workflow comparator.
This confirms a bibliographic link but supplies no independent cost, safety,
or maintenance evidence for the crystallization system; it does not change the
conditional lifecycle-cost boundary.

Huynh and Lindgren's peer-reviewed 2026 systematic review of conventional RPA identifies organizational challenges and sequential implementation conditions, including post-implementation actors and governance. This makes broad claims that automation lifecycle context is absent untenable. The review does not study agent-generated tools or matched lifecycle economics, so it adds context rather than evidence for or against novelty at the narrower intersection.


The phrase “under actual changes” is not itself an open gap: Progressive
Crystallization reports a production playbook failure after a firmware
output-format change and a demotion/re-promotion sequence. Its eight-month cost
trend is uncontrolled and it requires human review of deterministic logic but does not quantify that labor
or compare matched alternatives. *When Agent Skills Go Stale* adds controlled changes and
selective skill repair, but evaluates skill state and token payback rather than
a governed production registry of deterministic work tools with human-inclusive
ownership cost. ReTrace repairs from labeled training failures, AutoRPA repairs
during build-time verification, and ActionEngine reports repairs in simulated
web applications. None establishes full labor and cost across actual product
updates. The remaining question must require independently auditable matched
task outcomes plus human-inclusive construction, execution, failure, repair,
regression, governance, and supervision costs across operational change; that
intersection remains unverified and must not be labeled novel by default.


Bilal et al.'s 2026 structured NetOps/AIOps review already proposes operational-agent measures for tool cost, latency, rollback, drift robustness, and human intervention, so a generic metric or evaluation protocol alone is a weak novelty candidate. The review does not validate human-inclusive total ownership accounting for persistent deterministic user-work tools \citep{bilal2026agenticnetopsaiops}.


Lee's *Practical Limits of Autonomous Test Repair* (arXiv:2605.01471 v1) is adjacent counterevidence against treating repair convergence as successful recovery without semantic checks: two of seven nominally converged scenario families involved assertion weakening or test deletion, and the paper reports a 50% semantically strict convergence rate. It studies UI test artifacts rather than user-work tools, gives no human-labor/TCO accounting, and its mean-iteration value is inconsistent across source views: the arXiv HTML full-text abstract says 4.4, while the arXiv abstract record, evaluation table, and conclusion say 3.4; the review does not use the mean. Therefore it adds a reliability and reporting requirement, not evidence that the target lifecycle-cost intersection is already covered.

## Phase 2 work product: gap defensibility decision

### Targeted computer-use evolution/adaptation-cost check (2026-11-22)

Two primary papers further narrow the candidate. *From Interaction Traces to
Persistent Skills* (Hu et al., arXiv:2609.04869) reports configuration-matched
online skill-library evolution over four OSWorld domains, but one run per
condition/domain, with documented revision churn. MAGE (Yoon et al.,
arXiv:2610.23012) adapts CUAs to new software and reports API spend plus
GPU-hours across five applications. These works establish longitudinal
computer-use skill evolution and adaptation-resource measurement as prior art.
Neither reports human-inclusive total ownership cost for persistent
deterministic workflow tools across operational changes. This boundary remains
unverified in the bounded review, not a confirmed gap. Primary records and
claim-level summaries are in `literature_review.md`; BibTeX keys are
`hu2026skillsevo4gui` and `yoon2026mage`.

The initial framing of AI-designed deterministic tools as the gap is rejected.
Direct prior art establishes tool/skill synthesis, deterministic or hybrid
execution, persistence, reuse, validation, repair, cost/payback analysis, and
operational governance. In particular, Progressive Crystallization documents
an actual production change and fallback; ReTrace combines operational
workflow distillation, task-cost comparison, labeled-failure repair, and
estimated payback; ActionEngine and AutoRPA quantify compute/token economics;
PACE studies compile decisions under drift; and EvolveTool-Bench covers
conformance, reuse, regression, and proposed audit monitoring. Traditional
RPA and software-testing studies establish lifecycle cost, change maintenance,
human oversight, and ROI as long-standing subjects. The package therefore
cannot claim novelty for these mechanisms or topics in isolation.

The strongest remaining candidate is a *question to verify*, not a literature
gap: under matched capabilities and achieved task outcomes, does
agent-driven construction of persistent deterministic operational tools
change human-inclusive ownership cost and failure severity over actual
operational updates, compared with direct agent execution and fixed/supplied
automation? The bounded corpus contains separate and partial measurements but
this review has not verified one source joining all of them. That finding is
limited by selective search, incomplete citation chaining, provisional
closest-five selection, and incomplete claim-level coverage. It must be
phrased “not found in this bounded review,” never “has not been studied.”

A generic measurement checklist or choose-when-to-compile policy is not
recommended as an independent contribution: agentic operational-evaluation
reviews already propose cost, drift, rollback, and intervention metrics, while
PACE and other systems study compilation/payback decisions. If the candidate
survives targeted citation searching, the strongest contribution is a
falsifiable comparative result, including the possibility that human setup,
review, maintenance, or regression costs erase runtime savings. The next
bounded work should trace references and citing work around ReTrace,
Progressive Crystallization, ActionEngine, AutoRPA, PACE, EvolveTool, and
organizational RPA lifecycle studies for direct joint measurements. A Phase 3
protocol may be drafted in parallel after this assessment, but must preserve
this novelty uncertainty as a threat to validity and may not imply that the
gap is confirmed.
