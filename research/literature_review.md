# Literature review: persistent executable tools and agent capability reuse

## Trace compilation counterevidence: FlashScript

Sabouri et al.'s *FlashScript: Compiling Recurring Agent Workflows into Neuro-Symbolic Programs* (arXiv:2610.33876 v1, 2026-10-24) is a close new comparator. It turns a successful agent session into an executable program: actions and transformations become code, instance values become parameters, and scoped typed LLM calls remain only for decisions that need judgment. Its guidance uses guarded caching, codified judgments, and batching independent questions. On 120 WorkBench analytics tasks with Claude Haiku 4.5, the authors report correct, identical tool calls across runs, roughly 70-fold fewer input tokens, and one-third the runtime of a skill-guided agent; all 108 unseen instances of the same templates were solved. In a composite task setting, the skill-guided agent's accuracy fell to 23%, while the synthesized programs remained correct and consistent in the reported evaluation. These claims materially strengthen prior art for agent-session-derived executable programs, localized model judgment, recurring-workflow reuse, and measured token/runtime gains. The construction procedure is not an autonomous one-shot compiler: for each template a separate coding agent (Claude Code Opus 5.5) writes the skill and NSP using the selected best trajectory and supplied FlashScript instructions, while the reported per-run comparison does not include this authoring effort. The evidence is a preliminary single-model, single-benchmark study; the paper says the programs are assets for users to test and maintain but does not measure authoring labor, lifecycle maintenance, actual upstream changes, or ownership cost. The submission is an arXiv preprint, not a verified peer-reviewed publication. [Primary record](https://arxiv.org/abs/2610.33876) · [full paper](https://arxiv.org/html/2610.33876)

FlashScript cites *SKILL-DISCO*, which is also direct mechanism counterevidence: it formalizes procedural skills as reusable parameterized control-flow subgraphs and compiles them into callable, executable, verifiable skills. Its FSM-defined scope and ALFWorld/WebArena evaluation make it adjacent rather than identical to general application tools; the inspected paper reports success/turn efficiency, not full ownership economics or maintenance under external updates. ReTrace also cites the work. [Primary record](https://arxiv.org/abs/2606.26669) · [full paper](https://arxiv.org/html/2606.26669)

## Additional prior art: GUI program synthesis and trace compilation

### Production lifecycle counterexample: progressive crystallization

Malik's *Progressive Crystallization* (arXiv:2607.07052 v1, submitted 2026-07-08) is especially close to the broad lifecycle idea. It captures successful agent traces as reusable playbooks, promotes them through hybrid to deterministic execution after evidence thresholds, generates acceptance tests, and demotes playbooks when execution fails, safety checks fail, or tests regress. The paper reports one production cloud-networking system at Microsoft Azure Networking: over eight months the deterministic share rose from zero to about 45%, while per-incident agent cost fell by more than 70% as incident volume doubled. It describes a production playbook whose parser failed after a firmware update changed command output, followed by demotion to hybrid execution and re-promotion after clean runs. This establishes that agent-derived deterministic workflows have been observed through at least one actual operational change, in addition to promotion, regression-triggered fallback, and a production cost trend. The single example and uncontrolled cost observation do not provide matched outcomes or human-inclusive ownership accounting; ADAPT cannot claim the lifecycle mechanisms generally as novel.

The evidence is narrower than the paper's strong safety and generality language. It is a single-author arXiv preprint and a single-organization, single-domain observational report, without a matched control or independently auditable cost/labor decomposition. The paper specifies final human review of deterministic logic but does not report the labor incurred in discovery, review, test maintenance, and operations, nor a matched total ownership cost over actual changes. Its reported cost decline is platform-level and does not isolate crystallization from other changes. The resulting boundary is not simply whether production agent workflows can be crystallized and demoted: that mechanism is present here. The remaining empirical question, if not already addressed elsewhere, is whether alternative agent-designed tool strategies change human-inclusive lifecycle outcomes under matched task quality and authorized capabilities. [Primary arXiv record](https://arxiv.org/abs/2607.07052) · [full paper](https://arxiv.org/html/2607.07052)

### Companion architecture report: autonomous incident resolution

Malik's companion paper, *Autonomous Incident Resolution at Hyperscale: An
Agentic AI Architecture for Network Operations* (arXiv:2606.09122 v1), is a
separate architecture report with substantial overlap in the operational
system framing. It describes runbook-derived machine-executable playbooks, a
versioned skill registry, deterministic skill execution, closed-loop
verification, layered authorization and rollback, and progressive trust
promotion/demotion. It says playbooks are refined using execution outcomes and
human feedback. The paper reports more than 90\% resolution for supported
incident categories and a two-orders-of-magnitude resolution-time improvement,
but provides no sufficiently detailed denominators, matched protocol, raw data,
or cost/labor decomposition for independent assessment. It is a single-author
arXiv preprint; the primary record exposes no code/data repository or
peer-reviewed venue. Treat its numerical outcomes as author-reported claims,
not independently established causal evidence. The paper reinforces that
governed persistent skills, deterministic execution, and progressive autonomy
are already described together; it does not show that its skills are
agent-synthesized deterministic tools in ADAPT's specific sense or establish
their human-inclusive ownership cost
\citep{malik2026incidentarchitecture}.

Bilal et al.'s structured integrative review of agentic NetOps/AIOps (arXiv
v4, 2026-10-05) is adjacent evaluation-framework counterevidence. Its
185-record claim-linked corpus is organized around autonomy, tool scope,
evidence, assurance, evaluation, security, and governance. The authors propose
workflow-level reporting for tool cost, latency, rollback, drift robustness,
and human intervention, and state that the reviewed literature contains no
study primarily contributing longitudinal human-factors evaluation of an
operational LLM agent. This makes a generic evaluation or metric protocol a
weaker novelty candidate; the suggested measures are a review synthesis, not
a validated human-inclusive TCO protocol. The review concerns operational
NetOps/AIOps and does not examine persistent deterministic tools for general
user work. Its v4 does not cite Progressive Crystallization. Although the
HTML includes a February 2027 journal citation, only the October 2026 arXiv
preprint is counted here as available at this review date. [Primary arXiv
record](https://arxiv.org/abs/2605.12729) · [full v4
text](https://arxiv.org/html/2605.12729)

Xi's *Persona--Execution Separation* (arXiv:2608.27427 v2) is adjacent
governance and change-isolation work. It places a changing agent persona and
audited state-changing execution in separate trust domains linked by an
approval, information-flow, and audit bridge. The paper reports a development/
pilot case and mechanism checks, including a controlled replication in
regulated coding agents; it explicitly does not establish production
deployment beyond those settings. Its related-work section cites Progressive
Crystallization as a temporal lifecycle comparator, then distinguishes it
from PES's trust-domain placement. This is a verified forward citation, but
not independent validation of Malik's cost or safety claims. PES reports
bridge-overhead checks, not workflow construction, repair, or human-inclusive
ownership cost. [Primary arXiv record](https://arxiv.org/abs/2608.27427) ·
[full v2 paper](https://arxiv.org/html/2608.27427)

Hou et al.'s *ReTrace* (arXiv:2611.14492 v1, submitted 2026-11-10) is a high-proximity comparator. It combines an SOP with logged agent runs, extracts conditions and input provenance from agent reasoning, merges evidence-linked rules, and generates a reusable workflow whose code selects steps at runtime. On 79 internal production-platform procedures it reports 93.8% platform completion versus 96.8% for the agent and 24% lower task cost; the completion difference is -3.0 points with a 95% interval of [-8.0, 1.0]. This is not a demonstrated quality-adjusted cost advantage. The authors explicitly warn that platform completion can mislabel failures: on eight of 20 web-automation procedures the original agent had 0% successful web calls but 100% recorded completion; across test runs, 184 agent runs marked successful reported that the goal was not achieved and 454 lacked an outcome field. Among web calls, reported success was 86.6% for ReTrace and 27.3% for the agent. Mean enterprise task time increased from 153s to 163s even as median time fell from 68s to 37s; the result depends on whether failures and long-tail web calls are captured. The authors estimate about 75 executions to recover a $2.32 construction cost, transferring the public-benchmark construction estimate to enterprise cost. Public benchmark results are mixed: on tau-squared Bench, repaired workflows rise from 66.7% to 81.2% using training failures; on SOP-Bench, repair using labeled training feedback reaches 87.8% versus 85.5% for the agent. ReTrace is direct prior art for SOP-to-workflow distillation, planner-free repeated execution, operational task-cost comparison, and break-even estimation. Its approximately 75-run payback applies a $2.32 tau-squared Bench construction estimate to a $0.031 internal task-cost difference; the authors state enterprise construction uses a more expensive model. It is not measured enterprise break-even. Further limits: it evaluates new inputs to the same procedures rather than transfer to new procedures; SOP or tool changes may require rebuilding; no longitudinal change/maintenance study or human construction/review labor accounting is reported; static checks do not establish recovered rule correctness; and repair uses labeled training failures. Public domains are limited and the production procedures/platform are unidentified. It is an arXiv preprint; no peer-reviewed venue was established in the inspected record. [Primary arXiv record](https://arxiv.org/abs/2611.14492) · [full paper](https://arxiv.org/html/2611.14492)

Chen et al.’s *AutoRPA* (ICML 2026) directly synthesizes reusable RPA functions from ReAct GUI traces. A translator converts hard-coded actions into soft-coded element procedures; a builder uses multiple trajectories and retrieval-augmented code generation; verification iteratively repairs code and can fall back to ReAct. The full paper reports build token costs and states that this one-time token overhead is typically amortized after about four deployed tasks. This is a token-based estimate, not a total-cost or human-labor payback measure. In the GPT-5 AndroidWorld condition, AutoRPA uses 30.6k tokens at 75.9% success versus ReAct’s 142.5k at 74.1%; code-only uses 6.2k tokens (including model grounding calls) at 70.7%. The full AutoRPA condition can fall back to ReAct on tasks where no fully verified RPA exists, so aggregate cost and success should not be read as pure deterministic execution. Its results directly challenge novelty for generated reusable GUI workflows, iterative repair, robustness to task variation, and basic build/run token payback. The estimate is task/model-specific and excludes human setup and ongoing maintenance after actual UI releases. The default build uses three tasks per type and a final reward; dynamic element lookup depends on DOM/accessibility data. In MiniWoB++ the multi-layout task type passed build verification but failed to generalize across testing tasks. [AutoRPA proceedings](https://proceedings.mlr.press/v306/chen26ar.html) · [full primary paper](https://arxiv.org/html/2605.21082)

El Yadouni and Li’s *TraceCompiler* (arXiv:2608.02680) mines noisy agent traces and compiles evidence-supported dependencies into mostly deterministic workflows, preserving residual LLM decisions and abstaining when evidence is insufficient. It reports call reduction for one AppWorld intent (34 observed calls to 11 runtime calls) and passes 15/21 leave-one-out cases; it refuses a second irreversible intent whose direction is underdetermined. Crucially, the authors explicitly report no offline compilation cost or net efficiency claim. They also state that workflow versioning, invalidation, contract monitoring, and API-drift handling are absent, and authorization gating for irreversible actions is outside evaluation. Evidence is limited: one intent for out-of-sample execution, unreleased adapter/predictions for important analysis, and no production-volume compile/decline rate. This paper further weakens broad claims to trace compilation, evidence-backed dependency inference, or abstention, while its own limitations leave lifecycle economics and maintenance unresolved rather than novel by exclusion. [TraceCompiler](https://arxiv.org/abs/2608.02680)

Zhong et al.'s *ActionEngine* (arXiv:2602.20502 v2) is an even closer challenge to a broad tool-lifecycle claim. Its offline crawler builds an application-level state-machine graph of reusable UI operations; a one-shot planner links and compiles task programs; and a deterministic executor runs the compiled plan. On failure, a reactive patcher repairs a localized code/UI operation and commits general application-knowledge repairs back into shared memory. On 655 WebArena tasks, the paper reports 91.2% success, 3.2-fold lower latency and 8-fold lower query-time cost than Claude Code. Crawling costs $11.6--$37.2 and takes 36--260 minutes across four sites; the authors estimate compute-cost break-even after 39--101 tasks. This means persistent application modeling, deterministic compilation/execution, fallback repair, repair reuse, and compute-level break-even are already prior art. The Patcher was disabled in the reported evaluation after a separate warm-up refinement, and the tests use WebArena replicas rather than longitudinal upstream releases. The paper does not report human setup labor or total ownership cost across real maintenance events, so that narrower boundary remains a question for continued searching, not an established gap. [ActionEngine](https://arxiv.org/abs/2602.20502)

Two software-testing studies provide important adjacent counterevidence to any broad claim that GUI-automation maintenance or its human cost has not been measured. Alégroth et al. studied Visual GUI Testing at Siemens and Saab, measuring script repair plus verification after system changes and modeling return on investment. In the Siemens case, maintenance accounted for more than 60% of weekly test-automation effort; their cost model estimated ROI at roughly 180 weeks for regular maintenance versus 532 weeks for infrequent, large “big-bang” maintenance in the Saab setting. The work also identifies script length, control flow, experience, and maintenance cadence as cost drivers. It is a small industrial study of human-authored test scripts, not agent-designed work tools, and its ROI assumptions are context-specific. [Alégroth et al.](https://arxiv.org/abs/1602.01226)

Ngo et al.'s peer-reviewed ATUA study goes further on update-driven automation and human effort: its model-based testing approach was evaluated across 72 versions of nine Android apps, reporting about 32.6–33.8% less engineer effort than the next-best comparator while targeting changed code. ATUA is a regression-testing method, not a persistent agent tool for completing user work, and the human effort primarily concerns manually reviewing outputs/oracles. Together these studies mean that “nobody has measured automation maintenance labor or ROI” is false. The candidate question must be narrowed to the interaction of AI-generated reusable work-task tools with actual application changes, repair/regression, matched task quality, and complete ownership cost; even that intersection remains to be searched. [ATUA paper](https://arxiv.org/abs/2012.02471) · [ASE 2022 journal-first record](https://conf.researchr.org/details/ase-2022/ase-2022-journal-first-papers/14/Automated-Cost-effective-and-Update-driven-App-Testing)

Zhang et al.'s peer-reviewed *Accounting Horizons* case study is a closer organizational comparator than test automation. It follows a mature accounting RPA implementation from process selection and mapping through development, testing, release, and post-deployment operation, and compares it with an early-stage implementation. Its themes include workforce, IT governance, privacy/security, system sustainability, and success measurement. In the mature finance program, 67 bots were supported by eight FTE across RPA developers, process consultants, and external consultants. Interviews report that application and process changes create ongoing maintenance, can make bots obsolete, and sometimes lead organizations to avoid upgrades; the case also found no evidence of net FTE savings in the headquarters despite qualitative benefits, while another unit had workforce reductions. This work directly establishes that traditional RPA's end-to-end operations involve governance, maintenance labor, adoption, and outcome tradeoffs. Its evidence is exploratory and case-based rather than a comparable numeric per-bot TCO, and the bots were conventionally built rather than generated by AI agents. It further narrows the residual question but does not answer whether agent-generated reusable work tools change those economics. [CBS Research Portal record](https://research.cbs.dk/en/publications/robotic-process-automation-rpa-implementation-case-studies-in-acc/) · [DOI](https://doi.org/10.2308/HORIZONS-2021-084)

Dilhara et al.'s peer-reviewed FSE 2024 paper *Unprecedented Code Change Automation* adds an adjacent but important software-evolution comparator. PyCraft uses LLM-generated code variants and tests, static/dynamic filtering, and inferred transformation rules to automate repeated source-code changes across Python repositories. The evaluation covers 200 projects; the authors report 72 of 86 submitted code-change instances accepted or merged across 44 pull requests at the time of writing. Its process includes manual author-written unit tests and usefulness classification, execution of repository tests, and external maintainer review, but does not quantify the labor of these steps. This strengthens the counterevidence that LLM-assisted synthesis and validated application of reusable changes to evolving software are established. Its artifact is source code and its target is developer maintenance; it does not measure maintenance of agent-generated user-work tools or lifecycle cost. [ACM DOI](https://doi.org/10.1145/3643755) · [primary full paper](https://arxiv.org/abs/2402.07138)

Ylä-Kujala et al.'s peer-reviewed *Robotic process automation deployments: a step-by-step method to investment appraisal* adds a more explicitly quantitative conventional-RPA lifecycle comparator. Its design-science method maps deployment stages and discounts ex-ante implementation and ex-post operating costs, then compares equivalent periodic automation cost with the manual-process baseline. In the Estate Blend case, the model includes internal employee hours and indirect costs, service-provider development and testing, licenses, hosting, bug fixes, software updates, and substitution; the worked seven-process portfolio estimates roughly €270,000 cumulative present value over the assumed two-year investment and about 120% ROI. The authors caution that the single case is preliminary and assumption-sensitive, that maintenance categories are only roughly itemized, and that larger portfolios and longitudinal effects deserve further study. The operation/maintenance horizon is hypothesized to span eight quarters before extensive revisions; this is a model assumption, not eight quarters of observed follow-up. They identify process revisions and other business changes as possible causes of declining benefits over time, but do not evaluate observed change events longitudinally. This establishes that labor-inclusive, end-to-end RPA investment appraisal is prior art; it does not establish matched task quality or lifecycle economics for AI-generated reusable tools. Primary publisher article and metadata: [Emerald](https://www.emerald.com/bpmj/article/29/8/163/258070/Robotic-process-automation-deployments-a-step-by) · [DOI](https://doi.org/10.1108/BPMJ-08-2022-0418).

Schuppe, Eger, and Dinter's peer-reviewed *Agentic Workflow Generation* (HMD, version of record 2026-06-29) adds adjacent evidence on human setup labor in AI-generated workflows. Their multi-agent system resolves target-application master-data dependencies, and the hybrid mode leaves domain experts to validate functional plausibility and manually create missing master data. An exploratory study on nine real administrative workflows reports one-third lower creation time for the Instruct-model hybrid variant; quality was assessed by one evaluator, and failed generations were excluded from the syntax-correctness denominator. This is useful counterevidence to any assumption that workflow generation removes human work, but it does not study persistent agent-generated tools across actual post-deployment changes, matched lifecycle outcomes, or total ownership cost. [Springer version of record](https://link.springer.com/article/10.1365/s40702-026-01299-4) · [DOI](https://doi.org/10.1365/s40702-026-01299-4).

Two software-testing studies provide important adjacent counterevidence to any broad claim that GUI-automation maintenance or its human cost has not been measured. Alégroth et al. studied Visual GUI Testing at Siemens and Saab, measuring script repair plus verification after system changes and modeling return on investment. In the Siemens case, maintenance accounted for more than 60% of weekly test-automation effort; their cost model estimated ROI at roughly 180 weeks for regular maintenance versus 532 weeks for infrequent, large “big-bang” maintenance in the Saab setting. The work also identifies script length, control flow, experience, and maintenance cadence as cost drivers. It is a small industrial study of human-authored test scripts, not agent-designed work tools, and its ROI assumptions are context-specific. [Alégroth et al.](https://arxiv.org/abs/1602.01226)

Ngo et al.'s peer-reviewed ATUA study goes further on update-driven automation and human effort: its model-based testing approach was evaluated across 72 versions of nine Android apps, reporting about 32.6–33.8% less engineer effort than the next-best comparator while targeting changed code. ATUA is a regression-testing method, not a persistent agent tool for completing user work, and the human effort primarily concerns manually reviewing outputs/oracles. Together these studies mean that “nobody has measured automation maintenance labor or ROI” is false. The candidate question must be narrowed to the interaction of AI-generated reusable work-task tools with actual application changes, repair/regression, matched task quality, and complete ownership cost; even that intersection remains to be searched. [ATUA paper](https://arxiv.org/abs/2012.02471) · [ASE 2022 journal-first record](https://conf.researchr.org/details/ase-2022/ase-2022-journal-first-papers/14/Automated-Cost-effective-and-Update-driven-App-Testing)

## Newly screened direct prior art: generated tools and compilation economics

Lee, Jin, and Lee’s *DroidTool* (arXiv:2609.06792) is the strongest new counterexample to ADAPT’s broad architecture claim. DroidTool generates Python functions that operate on Android application databases, files, and settings, using human-authored developer documents. Its agentic pipeline proposes and specifies tools, implements them, creates relational tests whose operations establish one another’s preconditions, repairs failing implementations, and registers tools that pass. Across AndroidWorld, B-MoCA, and MobileSafetyBench, the authors report an average 4.47 percentage-point success improvement and 20.05% fewer interactions than GUI-only agents. This is direct prior art for generated, executable, verified, reusable application tools with iterative repair. Its scope depends on documented app-state access and human-authored technical documents; the paper does not quantify that human setup, test governance, actual upstream-update maintenance, permissions, or full ownership cost. It therefore contradicts broad tool-generation/verification/repair novelty while leaving only a narrower lifecycle-accounting question, still unverified.[DroidTool](https://arxiv.org/abs/2609.06792)

Ming et al.’s *When to Compile a Computer-Use Agent?* (PACE; arXiv:2610.02932) directly studies compilation payback and timing under failed attempts, unknown reuse, and GUI drift. It measures successful and failed compilation costs and matched agent/program serving costs, then evaluates an online policy against ReAct and adaptations of AutoRPA and ToolPro. The paper reports 2--16 uses to pay back successful compilation, and token savings in simulations over recorded task-arrival orders. It explicitly excludes human effort, latency, device resources, and program-maintenance effort; the online simulations use fixed family labels/cost profiles, and the live GUI study does not run the full online compilation policy. The stated cumulative bound controls cost under valid action-cost assumptions and does not guarantee task correctness. This makes compilation payback and drift-aware compile timing prior art, but not full lifecycle ownership accounting.[PACE](https://arxiv.org/abs/2610.02932)

Jiang, Xu, and Huang’s *PhoneCLI* (arXiv:2609.35671 v2) explores mobile applications externally and compiles navigation screens into deterministic callable replay commands. The agent routes to a command, verifies it, replays it without a VLM, and falls back to the original VLM for uncovered interactions or failures. It reports AndroidLab and AndroidWorld evaluations, including improved M3A success (61.2% to 65.5%) and 9% fewer tokens on AndroidWorld. This directly challenges novelty for compiling GUI navigation into reusable deterministic commands, even without app-internal APIs. It compiles navigation rather than complete task-specific business tools and does not evaluate app-version drift, command repair over time, offline human labor, or ownership break-even.[PhoneCLI](https://arxiv.org/abs/2609.35671)

Together these sources remove several broad claims from consideration: persistent deterministic tool creation, test-and-repair loops, compilation payback, and zero-VLM navigation replay each have direct prior art. ReTrace further combines operational workflow distillation, task-cost comparison, labeled-failure repair, and estimated payback. No novelty inference follows from the limitations reported by individual papers. The remaining search target is whether a joint operational study measures human setup and review, persistent reuse, real upstream changes, repair/regression, authorization/governance, task quality, and full cost under matched baselines. That intersection remains an unverified search question.


## Declarative UI interaction with measured setup cost

Wang, Li, and Chen’s *From Imperative to Declarative* (EuroSys 2026) presents the Declarative Model Interface (DMI), which places deterministic access, state, and observation primitives over existing Windows UI Automation controls. It separates the agent’s semantic policy from low-level navigation/interaction and does not require application APIs. In OSWorld-W tasks over Word, Excel, and PowerPoint, DMI with GPT-5 raises success from 44.4% to 74.1%, reduces LLM interaction steps by 43.5%, and reduces completion time by 39%; for GPT-5-mini, successful-run time is comparable despite fewer steps. The paper explicitly calculates setup cost: under three hours of automated modeling plus approximately 1.5 person-days of manual topology configuration per application. The model is version-specific but reusable across machines for the same application build.

DMI is important counterevidence to treating UI inefficiency as inevitable or to assuming that an API rewrite is required: a deterministic layer over accessibility interfaces can reduce repeated interaction cost. At the same time, its manual setup, version-specific model, coverage limits, and GUI fallback are lifecycle costs that should be measured. It is not an LLM-generated persistent workflow-tool registry and does not evaluate repair after future application updates or full ownership break-even. The reported completion-time metrics are calculated on successful cases, which limits direct cost interpretation.

## Agent-native interface synthesis and application evolution

Wu, Tao, and Guo’s [*A Decade in a Day*](https://arxiv.org/abs/2610.15765) (arXiv:2610.15765, 2026) is very close prior art for ADAPT’s architecture-level claim. Its DeskIF-Bench uses 255 artifact-verified tasks across six desktop applications and holds task, agent scaffold, and verifier fixed while varying application releases. It finds consistent performance gains in newer releases, linking them to discoverability, granularity, and observability. The authors then introduce ANIS, which discovers capabilities in installed applications, synthesizes atomic commands, validates them through application effects, and composes recurring sequences into goal-level commands released after replay on a fresh artifact.

On an expanded 368-task/eight-application evaluation, ANIS’s atomic interface reduces online tokens by about 73% relative to native SDK use and modestly improves success; goal-level commands raise reported success further. Interface generation takes 17.1–36.4 wall-clock hours per application. This is unusually direct evidence that AI-generated, deterministic, validated, persistent agent interfaces and their creation/runtime tradeoffs already exist. ADAPT cannot claim that broad architecture or synthesis mechanism as novel.

The paper does not establish full lifecycle economics: generation wall-clock time is reported, but decomposed human labor, monetary cost, reuse break-even, permission/governance overhead, or ongoing maintenance after real upstream updates are not. Its cross-version study measures the effect of historical application interfaces on agents; it is not an ANIS post-deployment repair study. The residual question is now narrower and still unverified: whether a controlled study of operational tool/interface ownership jointly measures reuse, real change-driven repair, regression, governance, supervision, and total cost under matched outcomes.

## Deterministic compilation and repetitive browser-workflow economics

Chundru's *Agentic Compilation* (arXiv v2, 2026) is a newly verified, very
close comparator. It compiles a user intent and sanitized DOM into a
deterministic JSON browser workflow, then executes repeated runs without model
calls; its design also describes lazy selector healing after failures. The
paper reports internal compilation success of 80--94% across extraction, form
filling, and technology-fingerprinting tasks, and 95--98% execution accuracy
for successful blueprints. It gives measured per-compilation model costs, but its 500-iteration
comparison is an illustrative estimate, not a controlled run against a measured
continuous-agent baseline: the paper labels the $150 and $15 figures as
estimates and contrasts them with a measured one-shot compilation call. This means ADAPT cannot claim
novelty for deterministic workflow compilation or inference-cost amortization
alone.

The evidence does not settle total lifecycle economics. The three task
modalities use proprietary enterprise DOMs, limiting independent replication;
the displayed cost framework does not count compilation labor, human review or
patch time, regression, permissions, or operational supervision. Although the
paper describes selector healing, it reports no longitudinal study of actual
interface changes to support its claim that recompilation is rare. Its
near-100% post-patch reliability framing is not a measured full-cost result.
The residual ADAPT question must therefore test matched outcomes and channels
while separately counting tool creation, eligible reuse, change response,
regression, governance, and human effort. Whether that joint boundary is novel
remains unresolved. ReTrace supplies a more direct operational cost/payback
comparison, so the residual concern is specifically whether human labor and
actual-change maintenance alter that comparison.

## Scope and evidence standard

This is a focused Phase 1 review of selected prior work relevant to ADAPT's central
claim: an LLM can invest effort in producing reusable executable capabilities
so later requests incur less repeated reasoning cost. It is not a systematic
review and does not establish coverage of literature through November 2026.
Only primary records inspected in this iteration are described as verified.

## Closest work: LATM

Cai et al.'s *Large Language Models as Tool Makers* (ICLR 2024) is the closest
direct challenge to broad ADAPT novelty. Its proceedings record describes two
phases: a tool-making LLM writes Python utility functions, while a tool-using
LLM applies them; generated tools are cached and subsequent requests can call
the cached API. The paper explicitly motivates amortizing the one-time
creation cost and reports lower inference cost for a GPT-4 tool maker plus
GPT-3.5 tool user relative to GPT-4 in both roles on complex reasoning tasks,
including Big-Bench.

This overlaps the proposed persistent-tool and cost-amortization mechanism.
It means those concepts alone cannot responsibly be presented as new. The
inspected proceedings page does not establish discovery of web workflows,
business application integration, explicit contracts and permission metadata,
regression gates, rollback, repair under controlled environmental mutations,
or lifecycle total-cost measurement. Those may be differentiators to test, not
novelty claims already demonstrated.

## Cumulative skills and iterative code: Voyager

Wang et al.'s *Voyager* (Transactions on Machine Learning Research, 2024;
initial arXiv version 2023) combines an automatic curriculum, an ever-growing
library of executable Minecraft skills, and iterative prompting that uses
environment feedback, execution errors, and LLM self-verification. Successful
programs are committed to the library, retrieved for later tasks, and composed
as the agent progresses. The paper reports experiments in Minecraft,
including comparisons, ablations, and transfer to a new world.

Voyager challenges any assertion that persistent, compositional, executable
capabilities or feedback-assisted code refinement are themselves novel. Its
domain is embodied Minecraft behavior; its iterative verification is not a
general enterprise integration or mutation-aware software maintenance
protocol. The paper identifies GPT-4 API cost as a limitation, but the
inspected material does not provide ADAPT's proposed lifecycle break-even
accounting. This is a scope difference, not proof that those extensions would
be novel.

The primary arXiv paper and official repository were inspected. The paper PDF
metadata identifies TMLR publication (03/2024); the corresponding OpenReview
forum was blocked by an automated browser check in this run, so that venue
detail is cross-checked against the paper metadata, not the forum page.

## Tool use as adjacent background: Toolformer

Schick et al.'s *Toolformer* (2023 arXiv preprint) trains a language model to
choose when and how to call a set of APIs and incorporate returned results.
The primary arXiv abstract describes calculator, question answering, search,
translation, and calendar tools. This is relevant to tool invocation but is
not persistent generation of workflow-specific deterministic programs. It is
therefore adjacent background rather than a closest competitor to ADAPT's
tool lifecycle.

## Web-agent benchmarks and reusable workflow evaluation

Zhou et al.'s *WebArena* (ICLR 2024; arXiv version posted 2023) provides a
self-hosted, reproducible environment with 812 instantiated intents across
e-commerce, forums, collaborative development, and content management. Its
evaluation checks functional task outcomes. The original GPT-4 baseline
reached 14.41% end-to-end success without the unachievable-task hint, versus
78.24% for human performance. The authors also found that success was
inconsistent across tasks generated from the same template and explicitly
identified memory mechanisms that reuse successful strategies as a direction
for future work. These results support realistic workflow evaluation and
challenge assumptions that repeated or templatically similar web tasks are
straightforward. They do not evaluate generated persistent tools, lifecycle
costs, or controlled software/environment mutation repair. WebArena avoids
live websites to make comparison reproducible; its results therefore do not
establish behavior under live service drift.

Le Sellier De Chezelles et al.'s *The BrowserGym Ecosystem for Web Agent
Research* (arXiv:2412.05467, 2024) unifies multiple web benchmarks under
common observation/action interfaces and pairs the environment with AgentLab
for reproducible experimentation. Its multi-benchmark results report
substantial variation by benchmark and model, with costs and average steps
also tabulated. This is useful methodological prior art for a future ADAPT
evaluation: a single benchmark would be a weak basis for general claims.
BrowserGym and AgentLab are evaluation infrastructure, not a persistent
generated-tool lifecycle or repair protocol. Their cost figures are
experimental agent-run costs, not a total-cost comparison including tool
authoring, maintenance, and human supervision.

Safety evaluation for computer-use agents is also established prior art.
RiOSWorld (NeurIPS 2025) defines 492 risky computer-use tasks spanning web,
social media, multimedia, operating-system, email, and office applications.
It distinguishes user-originated from environmental risks and evaluates both
risk intention and completion. This is relevant to any future governance
evaluation for ADAPT, but it does not study persistent generated tools,
tool-specific repair, or lifecycle economics. It narrows a broad claim that
computer-use safety evaluation is missing without resolving the narrower tool
lifecycle question \citep{yang2025riosworld}.

Together these sources narrow the defensible question: existing web-agent
benchmarks provide reproducible, stateful, long-horizon evaluation and
identify strategy reuse as relevant; the inspected work does not answer
whether generated deterministic tools improve lifecycle outcomes under
controlled interface changes. Software repair provides important
counterevidence but addresses a different unit of reuse. ASAP-Repair (APR
2024) uses API Usage Graphs and API-usage templates to repair API misuse; its
authors describe applicability on an established dataset and frame full-
fledged APR as future work. It repairs source-code API usage, not maintenance
of an agent's persistent workflow tool registry. BigBag (June 2026 preprint)
is a closer challenge: an agent generates executable AST transformations
encoding API-level fixes and tests transfer across client projects. Its
reported cross-project fix rate is 33.3% overall, rising to at least 80% for
updates where clients use the affected API uniformly. This establishes
reusable agent-generated repair artifacts for dependency-breaking source
changes. DepRepair (July 2026 preprint) further benchmarks LLM repair of
dependency updates using upstream release notes/API evidence and consumer
test oracles, reporting executable pass rates up to 89.5% in its evaluated
setup. These are significant counterexamples to broad claims that agentic
repair, API-change adaptation, or reusable repair programs are absent. They
do not evaluate persistent user-facing workflow tools, browser/UI mutation,
repeated operational execution economics, or human-supervised lifecycle
maintenance. Those distinctions remain candidate scope boundaries, not
established novelty.

Full-text inspection refines both repair summaries. BigBag's generation loop
uses compiler/runtime feedback, but the agent's own stopping condition does
not require an external success confirmation. The study therefore separately
reapplies each saved transformation to its seed project and runs a build;
only transformations passing that isolated verification enter cross-project
transfer evaluation. This verification improves the evidence over an
abstract-only reading, while still differing from a persistent registry with
policy-controlled deployment, regression suites, rollback, and ongoing
workflow operation. DepRepair is a single-call consumer-code patch approach
whose evidence filter, usage locator, and change-category guidance structure
upstream change information; each benchmark case has a Docker-based oracle
that runs consumer tests. Its strong pass rates are benchmark- and
backbone-specific, and the work does not generate reusable persistent tools.

## Computer-use and software-engineering agents

SWE-agent (NeurIPS 2024) studies how a purpose-built agent-computer interface
affects language-model performance on software engineering tasks. The paper
reports results on SWE-bench and HumanEvalFix, while the official repository
describes issue-driven repository repair. This is relevant counterevidence
for claims that agents cannot operate software environments or repair code;
its reusable interface and agent tools are not evidence of a persistent,
task-specific deterministic workflow-tool lifecycle.

OSWorld (NeurIPS 2024) provides 369 executable tasks in real computer
environments, spanning applications, file I/O, and multi-application
workflows, with reproducible initial-state setup and execution-based checks.
Its paper reports over 72.36% human success and 12.24% for its best model in
the evaluated setup. It is important benchmark infrastructure for broad
computer-use evaluation, but does not compare generated tools, persistence,
repair, or lifecycle cost. Thus, OSWorld and WebArena are relevant when
choosing evaluation settings; their benchmark contributions rank below direct
tool-generation mechanisms in architectural proximity to ADAPT. SWE-agent is
closer to maintenance and executable software action, but its target is
repository issue resolution rather than reusable user-workflow tools.

## Synthesis and unresolved evidence

Prior art already covers reusable generated functions with explicit cost
amortization (LATM) and a growing library of executable skills with feedback
and later reuse (Voyager). ADAPT's potentially defensible contribution is
therefore an empirical question about lifecycle economics and controlled
maintenance in changing multi-step software workflows, with measured human
oversight and regression risk. The inspected sources do not establish that
this gap is unoccupied across the full literature. Work on software repair,
API integration, skill memory, and agent orchestration still needs to be
searched and compared before any novelty conclusion.

## Recent procedural-memory and skill-lifecycle counterevidence

### Skill-Pro (initially titled ProcMEM)

The arXiv identity discrepancy noted in the pilot log is resolved: arXiv
2602.01869 is one versioned work, initially titled *ProcMEM: Learning
Reusable Procedural Memory from Experience via Non-Parametric PPO for LLM
Agents* and retitled *Skill-Pro: Learning Reusable Skills from Experience
via Non-Parametric PPO for LLM Agents* in v3. The current arXiv record notes
ICML 2026 acceptance, and the PMLR proceedings record confirms the title,
authors, volume 306, and pages 88574--88595. The full paper describes skills
with activation, execution, and termination conditions; semantic-gradient
candidate refinement, a PPO trust-region verification gate, and score-based
maintenance; and in-domain, cross-task, and cross-agent evaluation. Its
execution policy still uses an LLM to produce primitive actions conditioned
on a selected skill. Therefore it is strong counterevidence for learned,
verified, evolving procedural memory and capability accumulation, but it
does not establish that those skills are deterministic software tools or
that it evaluates external workflow drift, approval-gated deployment, or
total lifecycle ownership cost. The paper's own related-work section cites
Voyager and Toolformer, consistent with their inclusion as contextual prior
art. Bibliographic identity and publication status are now verified against
arXiv and PMLR primary records.

SkillCraft (2026 arXiv preprint) is a direct challenge to the broad ADAPT
mechanism. It provides a library for executable code-based skills composed
from atomic tools, validates them before saving, retrieves and executes them
for later tasks, and measures success, token use, cost, and reuse. Its paper
reports results over 126 tasks and reductions of up to 79% in average tokens
and 75% in average cost for GPT-5.2 in the reported comparison; these are
benchmark-specific results, not total lifecycle costs, and the selected
efficiency averages are computed on tasks where both modes succeed. It does
not evaluate repair after controlled environmental changes, deployment
approval, or ongoing workflow maintenance. This evidence means persistent
executable skill composition and benchmarked reuse efficiency cannot be
presented as ADAPT novelties. Failures can lead agents to retry exploration
and rebuild candidate skills, but the paper does not evaluate repair after
controlled environment mutations. A cross-model study finds that creator
quality determines whether token efficiency improves or worsens (reported
savings range from 81\% to a 48\% increase in tokens across creator/executor
pairs); deeper hierarchies can also accumulate errors. This is relevant
counterevidence to assuming that skill reuse is uniformly beneficial.

AFTER (2026 arXiv preprint) evaluates procedural-memory evolution in 382
enterprise tasks spanning six roles and 22 skills, including local
improvement and cross-task, cross-role, and cross-model transfer. It is
important counterevidence for the idea of evaluating whether accumulated
procedural capabilities transfer across workplace workflows. Its skill
representation and evaluation target differ from generated deterministic
software tools and do not establish lifecycle total-cost or mutation repair.
SPEM (2026 arXiv preprint) likewise stores reusable compositions derived from
successful executions and reports efficiency outcomes on ALFWorld and
SkillsBench. It reinforces that structured, cumulative skill memory and
reuse-efficiency evaluation are active prior art.

Hu, Liang, and Zhu's *From Interaction Traces to Persistent Skills* (arXiv
2609.04869) is closer on longitudinal computer use: an online system stores,
versions, retrieves, and revises procedures using interaction trajectories
and evaluator feedback. A configuration-matched empty-library comparison
covers four OSWorld application domains; observed post-warm-up differences
favor the evolving library by 5.7--18.6 percentage points, but only one
condition/domain run is reported. The paper also documents revision churn:
repeated accepted edits for a GIMP task coexist with success in only 2 of 35
iterations. This is direct prior art for persistent skill evolution and
longitudinal desktop-agent evaluation, while its textual procedural skills,
single runs, and absent labor/cost accounting do not answer the proposed
matched ownership-cost comparison.

Yoon et al.'s MAGE (arXiv 2610.23012) adapts computer-use agents to new
applications using user manuals for execution-time plans and training-time
task/trajectory generation. Its adaptation-cost analysis reports an average
$37.83 API cost and 46.62 GPU-hours across five applications for the selected
UI-TARS-1.5 setup. These resource measures make adaptation cost an established
computer-use outcome, but they do not include a human-inclusive lifecycle
ledger or repeated maintenance after actual operational changes, and the
artifact is a learned GUI policy rather than a persistent deterministic
business-work tool. The two papers further narrow the candidate question;
they do not establish the joint comparison or its novelty.

Cost-aware skill rewriting reports cost/quality trade-offs for procedural
instructions, while a separate empirical study attributes functional failures
and efficiency regressions to loaded skills. These works challenge any simple
assumption that persistent reuse necessarily improves total efficiency or
reliability. They measure skill-context costs and skill-induced regressions,
not construction, deployment, repair, regression-testing, and human
supervision costs for deterministic workflow tools. The gap is therefore
narrower than stated earlier, but remains unverified beyond the searched
sources. The bounded protocol and its coverage limits are recorded in
`research/search_log.md`.

## Organizational implementation conditions

Huynh and Lindgren's peer-reviewed 2026 systematic review synthesizes conventional RPA implementation conditions using PRISMA and Kitchenham guidance. The authors report 12 organizational challenge categories and seven sequential technical, organizational, and strategic conditions; their review emphasizes infrastructure knowledge, organizational/process capabilities, multiple actors across pre- and post-implementation, and governance. This is useful counterevidence to any framing that treats deployment and ongoing organizational work as peripheral. It is a review of conventional RPA, not a study of agent-generated persistent tools or matched lifecycle costs, and its synthesis does not resolve ADAPT's narrower empirical question. [Primary publisher full text](https://link.springer.com/article/10.1007/s10257-026-00721-0).

Primary case evidence further establishes conventional-RPA lifecycle economics and change-related maintenance. The USDA Food and Nutrition Service's three-state SNAP RPA evaluation includes startup, implementation, recurring maintenance, monitoring, and reporting costs. Georgia staff report modifying the bot when the underlying Gateway system changes; the case's modeled benefits exceed costs within one year, while Connecticut's modeled benefits remain below costs even at ten years. Results are state-specific and assumption-dependent, and the report does not study agent-generated tools or quantify human repair time \citep{usda2022snaprpa}. Park et al.'s single-hospital study describes RPA monitoring scheduled four times daily from January 2021 through December 2024, with more than 700 alerts reported over three years and human engineering/management investigation. The abstract describes three years while methods provide those calendar dates; preserve this duration discrepancy rather than assert a four-year outcome window. It establishes longitudinal operational monitoring and failure follow-up, not automation-tool maintenance labor or TCO \citep{park2025rpahealthmonitor}. Zubler et al.'s qualitative study reports an RPA bot failing after an unannounced IT change and interviewees' perception that keeping bots updated can require more effort than the original task; this is case-specific perception rather than measured labor \citep{zubler2025oldways}.

Adjacent software-engineering evidence also studies maintenance of agent-generated artifacts. Sawada et al.'s arXiv v1 mines 3,238 commits affecting AI-generated files across 100 repositories and reports that 83.21\% of modifications to those files were authored by humans. This makes it unsafe to imply that post-generation maintenance of agent artifacts is unstudied generally. However, commit authorship is not labor time or cost, the unit is source code rather than operational user-work tools, the sample excludes Codex, and the official EASE 2026 program verifies its Short Papers and Emerging Results presentation, though no proceedings DOI is asserted \citep{sawada2026agentcodemaintenance}.

## Workflow automation and the missing cost boundary

Průcha, Matoušková, and Strnad’s *Are LLM Agents the New RPA?* is now a
particularly relevant empirical baseline. The official publisher record and
abstract confirm the article metadata and online date (2026-09-23); direct
full-text retrieval returns 403, so detailed method/results below follow the
inspected arXiv v1. The article compares UiPath Studio with Anthropic’s Computer Use Agent on
three standardized RPA Challenge processes. Each process was run ten times per
technology except one process where the agent completed only a single failed
attempt. The authors report RPA was faster; it completed all ten runs on P2/P3,
while the agent completed nine and six, respectively. The paper notes that
the small-sample success differences were not statistically significant. Development effort is
only a preliminary single-developer observation. The article explicitly
limits cost comparison to direct API spend and excludes licenses, runtime
infrastructure, developer effort at scale, monitoring, and failed/retried
runs. It therefore challenges claims that visual computer use is inherently
more efficient in execution, but does not settle total ownership economics or
compare generated persistent tools. Its tasks and technology choices are
narrow; use it as a baseline, not a universal RPA-versus-agent result.

Wornow et al.'s *Automating the Enterprise with Foundation Models* (PVLDB
2024) adds an enterprise-scale comparator. Interviews and case studies at a
hospital and a B2B enterprise report RPA deployment periods of roughly 12--18
months, brittle workflows, and human monitoring burden; in one invoice-
processing case, two FTEs continuously monitored and debugged the bot. These
are retrospective case-study reports, not a controlled estimate of costs for
AI-generated tools. The paper proposes ECLAIR, a multimodal foundation-model
workflow system, and evaluates 30 WebArena tasks: workflow-step identification
reaches 93%, completion from documentation 40%, and workflow-completion
classification 90% precision / 84% recall. ECLAIR is model-driven GUI
execution; it does not generate deterministic persistent application tools or
measure their construction-to-maintenance TCO. Its results therefore refine
the RPA baseline and show the reliability gap such a system must close, but do
not establish the ADAPT lifecycle hypothesis.
Source: complete PVLDB paper and publication metadata,
<https://www.vldb.org/pvldb/vol17/p2805-wornow.pdf>,
<https://doi.org/10.14778/3681954.3681964>.

This evidence sharpens the UI/API cost question. A fair ADAPT-related study
would need matched task capability and permissions, report API-backed and
UI-only tasks separately, and include construction, validation, recurring
execution, failures/retries, change repair, regression checks, governance,
and human labor. The existing RPA comparison already measures execution and
limited development effort, while the skill-staleness paper estimates
maintenance-token payback and EvolveTool-Bench measures generated-tool
conformance. Those partial overlaps make “total lifecycle cost” alone an
insufficient novelty statement; the candidate contribution must specify the
unit of automation, channels, controls, and jointly measured outcomes.

## Primary sources inspected

- LATM ICLR proceedings: <https://proceedings.iclr.cc/paper_files/paper/2024/hash/ed91353f700d113e5d848c7e04a858b0-Abstract-Conference.html>
- Voyager arXiv paper: <https://arxiv.org/abs/2305.16291>
- Voyager official implementation: <https://github.com/MineDojo/Voyager>
- Toolformer arXiv paper: <https://arxiv.org/abs/2302.04761>
- WebArena ICLR proceedings: <https://proceedings.iclr.cc/paper_files/paper/2024/hash/4410c0711e9154a7a2d26f9b3816d1ef-Abstract-Conference.html>
- WebArena arXiv paper: <https://arxiv.org/abs/2307.13854>
- BrowserGym ecosystem paper: <https://arxiv.org/abs/2412.05467>
- BrowserGym official repository: <https://github.com/ServiceNow/BrowserGym>
- ASAP-Repair primary paper and APR24 DOI: <https://arxiv.org/abs/2402.07542>, <https://doi.org/10.1145/3643788.3648011>
- BigBag primary arXiv paper (v1 submitted 2026-06-23): <https://arxiv.org/abs/2606.24446>
- DepRepair primary arXiv paper (v1 submitted 2026-07-20): <https://arxiv.org/abs/2607.17957>
- SWE-agent primary arXiv paper: <https://arxiv.org/abs/2405.15793>
- SWE-agent official repository: <https://github.com/SWE-agent/SWE-agent>
- OSWorld primary arXiv paper: <https://arxiv.org/abs/2404.07972>
- OSWorld official repository: <https://github.com/xlang-ai/OSWorld>
- SkillCraft primary arXiv paper: <https://arxiv.org/abs/2603.00718>
- AFTER primary arXiv paper: <https://arxiv.org/abs/2606.23127>
- Cost-aware skill rewriting primary arXiv paper: <https://arxiv.org/abs/2606.09421>
- Skill-induced failures primary arXiv paper: <https://arxiv.org/abs/2608.11888>
- SPEM primary arXiv paper: <https://arxiv.org/abs/2610.26995>
- FAVA primary arXiv record and full paper: <https://arxiv.org/abs/2607.27267>
- AuthorizationBench primary arXiv record: <https://arxiv.org/abs/2610.27548>
- Deprecated API study primary arXiv paper: <https://arxiv.org/abs/2406.09834>
- *When Agent Skills Go Stale* primary arXiv record and full text: <https://arxiv.org/abs/2611.22525>, <https://arxiv.org/html/2611.22525>
- *Beyond Task Completion* / EvolveTool-Bench primary arXiv record and full text: <https://arxiv.org/abs/2604.00392>, <https://arxiv.org/html/2604.00392>
- Průcha et al., *Are LLM Agents the New RPA?*, publisher article and earlier primary arXiv version: <https://doi.org/10.1080/23311975.2026.2724760>, <https://arxiv.org/abs/2509.04198>


## Authorization, approval, and API-evolution counterevidence

FAVA (2026 arXiv preprint) separates LLM interpretation of task permissions from
deterministic lowering to an evidence-backed permission graph, SMT authorization,
and runtime enforcement. It therefore provides direct adjacent prior art for
permission-controlled agent actions and runtime governance. Its reported 90.5%
decision compliance is tied to its aggregate evaluated scenarios; the paper does
not study generated persistent workflow tools or their construction and ownership
costs. AuthorizationBench (2026 arXiv preprint) evaluates delegated authorization
with 286 executable tasks and 6,864 trajectories across model, reasoning, and
harness configurations. It reports out-of-authorization actions in 19.2% of the
evaluated trajectories, showing that task completion and additional reasoning do
not guarantee authorization alignment. This is benchmark counterevidence for
assuming human approval/governance is already solved; it does not evaluate
deterministic tool lifecycle economics.

Wang et al.'s study of deprecated APIs in LLM code completion (arXiv 2024)
examines 28,125 prompts across 145 deprecated/replacement mappings in eight
Python libraries and tests two lightweight mitigation approaches. This adds
empirical API-evolution evidence beyond source-code dependency repair, but its
object is code completion rather than persistent agent-generated operational
tools. Neither this study nor the authorization works establish that a combined
construction, repeated execution, environmental mutation, repair, regression,
approval, and human-cost evaluation is novel. ReTrace further covers
operational workflow construction, runtime task cost, labeled-failure repair,
and estimated break-even, but does not report human construction/review labor
or longitudinal actual-change maintenance. The narrow lifecycle question
remains unverified.

## Recent evidence on skill staleness and generated-tool conformance

Akgül et al.'s November 2026 preprint, *When Agent Skills Go Stale*, directly
addresses part of the previously open change-maintenance question. Across
TerminalBench-2, IRS-form completion, AppWorld, and ScienceWorld, it compares
the same retained skill state before and after controlled changes such as
configuration updates, revised form fields, renamed API endpoints, and moved
objects. It finds that stale skills can reduce accuracy or erase execution
savings. Its selective-maintenance procedure replays checks derived from
successful executions, verifies whether differences conflict with saved
state, repairs and validates affected content, and rebuilds when local repair
is insufficient. In tax-form conditions, reported model-token savings repay
maintenance after about 21--42 later uses relative to retiring the stale skill; against
continued stale reuse, reported payback is 39--105 uses in the same IRS-form
token accounting, which assumes no intervening maintenance. This is direct counterevidence to
any broad assertion that maintenance of reused skills under environment
changes, or a skill-level payback analysis, remains unstudied. ReTrace reports
operational workflow payback too, but uses a transferred build-cost estimate
and does not model long-term human maintenance under actual SOP/tool changes.

The scope still differs from ADAPT's proposed operational software lifecycle.
The paper studies instructions, code, and associated skill resources, and its
execution cost is agent turns or environment steps. It explicitly excludes
creating and maintaining the skill from its base execution-cost measure, with
maintenance payback reported separately; it does not measure human oversight,
deployment approval, or a persistent registry of deterministic workflow
software. Accordingly, the human-inclusive full-ownership boundary under real
SOP/tool changes remains a question for further review, not an established
gap.

Kaliyev and Maryanskyy's *Beyond Task Completion* (EvolveTool-Bench; arXiv
v2, accepted at the KDD 2026 Workshop on Agentic AI Evaluation and
Trustworthiness per its arXiv record) is direct counterevidence to a novel
benchmark contribution centered on generated-library quality. Its sessions
separate seed, gap, variant, composition, regression, and adversarial roles;
it preserves generated source and reports held-out tool conformance, correct
versus incorrect reuse, and audit traces. The paper's current strict pilot is
limited: eight verified-subset sessions and 51 graded decisions per pass,
with the API-orchestration session excluded pending complete verifiers. In a
separate Haiku probe, 215 of 222 preserved tools scored zero on their held-out
capability suite. The authors also position its audit trace as a schema for
post-deployment monitoring. These findings are pilot- and protocol-specific,
but the benchmark already covers much of the proposed artifact-level
validation, regression measurement, and monitoring instrumentation. Its
empirical subset is narrower than the 99-task design, and it does not count
construction/upkeep labor or human oversight, or test autonomous repair after
real upstream workflow changes.

Together these papers materially narrow both the cost and benchmark
contribution candidates. The remaining possible distinction is a joint
evaluation of deterministic operational workflow software that accounts for
construction, execution, changes, repair, regression/conformance, governance,
and human labor. EvolveTool-Bench already covers generated-tool reuse,
composition, regression/conformance, and a proposed monitoring trace. No
novelty follows from the residual formulation: the search remains selective,
and the joint ownership-cost boundary needs further primary-source checking.

## Computer-use efficiency and matched modality evidence

Abhyankar et al.'s peer-reviewed *OSWorld-Human* study (MLSys 2026) directly
measures latency in computer-use agents. Its detailed profiling of Agent S2
and GTA1 on 39 OSWorld tasks finds that large-model planning, reflection, and
judging account for most elapsed time; screenshot capture and action execution
are small shares in those profiled systems. Its trajectory analysis evaluates
16 agents against human-annotated paths for 369 tasks and reports 2.7--4.3
times as many steps as the reference trajectories. This substantiates the
practical concern that current computer-use agents can be slow and take
unnecessary steps. It also refines the mechanism: repeated LLM reasoning and
history growth are major measured latency sources, so visual I/O alone should
not be blamed. The work does not evaluate persistent AI-designed tools or
their construction and maintenance costs. Sources: official MLSys 2026 record
and full paper, <https://proceedings.mlsys.org/paper_files/paper/2026/hash/5edb57c05c81d04beb716ef1d542fe9e-Abstract-Conference.html>,
<https://arxiv.org/html/2506.16042>.

Zhou et al.'s 2026 arXiv preprint, *GUI vs. CLI*, is a direct matched
execution-layer comparison on 440 tasks across 18 applications and 12
workflow categories. GUI and skill-mediated CLI conditions share goals,
initial states, and executable final-state verifiers, with modality-native
actions. Their strongest native GUI configuration reports 59.1% full pass
and 455.8 seconds mean task time; the strongest original-skill CLI reports
48.2% and 188.1 seconds. Those peak configurations use different models.
In a same-model GPT-5.4 comparison, the GUI system reports 59.1% and 455.8
seconds versus Codex CLI's 24.3% and 254.4 seconds, but the harnesses still
differ. Verifier-guided patching of CLI skills raises success to 69.3% and
reduces time to 162.6 seconds; the authors explicitly treat this as a
verifier-informed coverage upper bound, not a deployable baseline. The skill
library predates the agent run and comes from CLI-Anything, which independently
provides substantial prior art for AI-built persistent, validated application
CLIs. The GUI-vs-CLI study does not include their construction or maintenance
costs. Thus this paper already supplies a matched GUI/skill
interface benchmark and per-task time measure, weakening novelty claims for
that benchmark design alone. Its evidence also shows why it is unsafe to
assume that GUI always loses: the interface embeds workflow structure, while
programmatic skill coverage and contracts determine CLI capability. Source:
arXiv v1 and full text, <https://arxiv.org/abs/2606.24551>,
<https://arxiv.org/html/2606.24551>.

MCPWorld (arXiv 2025) compares GUI-only, MCP-only, and hybrid computer-use
agents on 201 tasks in white-box applications, using internal application
state to verify completion. Its preliminary single-framework results are
70.65%, 53.23%, and 75.12% success, respectively. The paper attributes much
of the MCP-only gap to incomplete tool coverage and hypothesizes that longer
MCP descriptions may contribute to a success decline on some medium-length
tasks. It therefore challenges
the assumption that API access is inherently better and supports evaluating
hybrid channels and interface coverage. It reports no execution-latency or
full lifecycle cost comparison, and the API tools are supplied by the
benchmark rather than generated and maintained by the evaluated agent.
Source: primary arXiv v1 and full text,
<https://arxiv.org/abs/2506.07672>,
<https://arxiv.org/html/2506.07672>.

Liu et al.'s *SkillRevise* (Findings of EMNLP 2026) is a verified forward
citation from SkillCraft and additional counterevidence on skill acquisition.
It starts from an imperfect authored skill, diagnoses execution and verifier
evidence, applies bounded trace-conditioned revisions, re-executes candidates,
and retains the best observed version. Its evaluation spans five benchmark or
domain settings and multiple models; the paper reports GPT-5.5 SkillsBench
success increasing from 36.05% without a skill and 39.53% with one-shot skill
generation to 61.63% within three revision rounds. This supports execution-
grounded refinement of procedural artifacts. The skill is guidance consumed
by an LLM rather than deterministic workflow software, and its evaluation does
not measure upstream service changes, deployment governance, authoring labor,
or total ownership cost. It narrows any broad claim that feedback-based skill
revision is unstudied but does not resolve the operational-tool cost question.
Sources: primary arXiv record and full v4 paper,
<https://arxiv.org/abs/2606.01139>,
<https://arxiv.org/html/2606.01139>.

Two additional 2026 preprints sharpen the skill-maintenance counterevidence.
*CoEvoSkills* (COLM 2026 according to its arXiv record) co-evolves a
multi-file procedural skill package with an independent surrogate verifier,
using a ground-truth oracle for final escalation. Its SkillsBench experiments
report 71.1% for the full framework, versus 41.1% without the verifier and
42.4% without evolution in single-run ablations; the paper also documents
surrogate/oracle disagreement and counts 4.1 verification cycles and 2.4
oracle rounds per task on average. These are skill-quality and process-count
results, not deterministic application-tool or full ownership-cost results.
Sources: <https://arxiv.org/abs/2604.01687> and the full v3 paper at
<https://arxiv.org/html/2604.01687>.

*Reflect, Revise, Reuse: Training-Free Skill Evolution for GUI Agents*
(*EvoSkill-GUI*, arXiv v1) directly revises structured GUI skill packages at
inference time and evaluates transfer across MobileWorld, AndroidWorld, and
OSWorld. Its full paper reports 22/30 versus 12/30 on a MobileWorld held-out
task split. On MobileWorld under a comparable pass@3 budget, it reports 94.75M
tokens and 69.5% accuracy versus 103.00M tokens and 62.8% for pass@3. It does
not account for human construction/maintenance labor or frequent real-world UI
updates; the authors note there is no formal verifier to veto harmful skill
edits, and GUI execution remains model-driven. This directly weakens a broad
claim that deployment-time GUI-skill revision and reuse are unstudied, while
not establishing deterministic application operations or ownership economics.
Sources: <https://arxiv.org/abs/2609.17653> and the full v1 paper at
<https://arxiv.org/html/2609.17653>.

Taken together, these studies establish both sides of the present motivation:
repeated computer-use execution can carry substantial latency and excess
steps, but the bottleneck is often model reasoning and the relative success of
GUI versus CLI depends on workflow representation, model/harness, and coverage
of the programmatic skill layer. A remaining question about agent-designed
persistent tools must include their creation and maintenance costs; it cannot
claim novelty for comparing GUI and programmatic interfaces, measuring
Computer Use latency, or testing skill coverage in isolation.

CLI-Anything (Yang et al., 2026 preprint) is a particularly close implementation
of the broad ADAPT premise. Its harness-generation procedure is explicitly
written for coding agents: analyze the target application's backend and data
model; expose persistent state, typed commands, JSON inspection, and real
backend execution; validate output through planned unit, E2E, installed-CLI,
and agent task tests; generate a `SKILL.md`; and distribute the resulting CLI
through a registry. The associated GUI-vs-CLI benchmark uses pre-existing
CLI-Anything skills as its programmatic condition. The CLI-Anything paper
reports Blender and Slay the Spire II case studies and catalog/usage signals;
its own limitations call for a future scenario-level benchmark and benchmarkable
artifact tasks. It does not quantify harness-generation labor, maintenance
cost after application updates, or a reuse break-even point. It does include
backend and artifact validation, and the live-game case includes tests for
regression risk. This means that persistent agent-built deterministic
interfaces with validation and agent-facing skill discovery are already
substantial prior art. Any ADAPT distinction must be much narrower than that
architecture and still needs a direct novelty search. Sources: full primary
arXiv paper and official repository SOP,
<https://arxiv.org/abs/2606.03854>,
<https://arxiv.org/html/2606.03854>,
<https://raw.githubusercontent.com/HKUDS/CLI-Anything/main/cli-anything-plugin/HARNESS.md>.


## Harness configuration cost and the missing setup boundary

Voria et al.'s arXiv v1 report *How Do Developers Maintain and Evolve Their
Agents' Instructions? An Empirical Study* proposes mining changes to repository-
level Agent Context Files (ACFs), relating maintenance categories to subsequent
agent-generated code metrics, and measuring change timing/frequency. The paper
describes a planned study and preliminary data-pipeline counts; it does not
report completed findings. Its target artifacts govern coding-agent behavior,
not deterministic operational tools, and its planned outcomes are code-quality
proxies rather than task success, repair effort, or lifecycle cost. It is
therefore relevant evidence that maintenance of persistent agent artifacts is
an active research question, but not evidence about ADAPT's operational-tool
economics. Source: arXiv v1 and complete paper,
<https://arxiv.org/abs/2606.25257>,
<https://arxiv.org/html/2606.25257>.

Park et al.'s 2026 arXiv preprint *System Optimizations for Cost-Efficient
Agent Harnesses* studies a different cost layer from ADAPT: the fixed agent
execution harness. It profiles traces and introduces Agency, an interposition
platform for applying reusable cost optimizations to existing Claude Code,
Codex, and basic harnesses. Its controlled evaluation spans 100 software
engineering tasks and 100 OfficeQA tasks. Combined optimizations average a
0.77 cost ratio and 0.97 accuracy ratio relative to baselines; the authors
report reductions up to 35% for these techniques and up to 2.6x across harness
configurations. This is evidence that prompt/tool/runtime scaffolding affects
recurring model cost and belongs in controlled comparisons. It does not create
persistent application-specific workflow tools, and its cost model does not
include the labor of creating and maintaining those tools. The authors also
note that benchmark traces are shorter than real-world traces and some
opportunities are estimated retrospectively. Source: arXiv v1 and complete
paper, <https://arxiv.org/abs/2611.12122>,
<https://arxiv.org/html/2611.12122>.

Naresh Jain's practitioner experiment *Are Harnesses Worth the Cost?* offers a
closer test of deterministic feedback during agentic software construction,
though it is neither peer-reviewed nor a test of AI-generated persistent
workflow tools. In ten runs per condition on one greenfield Java service, a
human-authored behavioral harness did not change GPT-6 Sol's observed 10/10
acceptance but raised mean token use about 10.5-fold, time nearly threefold,
and estimated per-run cost about sevenfold ($2.679 versus $0.406). For GPT-6
Luna it raised acceptance from 3/10 to 10/10; the harnessed Luna estimate was
$0.273 per run, below the unharnessed Sol estimate. All conditions used an
independent 178-check acceptance suite. These results suggest that the value
of deterministic feedback depends on model capability and outcome reliability,
not simply on interaction count. They are highly conditional: the task was one
detailed brief, the sample was small, guides and sensors were bundled,
reported costs were API-equivalent rather than billed, and the experiment
explicitly excluded authoring, review, and maintenance of the contracts and
harness as well as failure diagnosis/repair labor. The author is Specmatic's
founder and used Specmatic in the experiment; this relationship and the
non-peer-reviewed status should remain visible. Source: full primary report,
<https://martinfowler.com/articles/are-harnesses-worth-the-cost.html>.

Together these works sharpen the remaining question. The comparison must
control the fixed harness and count both the upfront creation/maintenance of
agent-generated application tools and their conditional per-run effect on
success, severity, latency, model cost, and human work. Neither source
establishes that this combined lifecycle question is novel. ReTrace's task-cost
comparison still omits human build/review and actual-change maintenance, but
it rules out claims that operational workflow cost and payback were not
studied.


Lee's *Practical Limits of Autonomous Test Repair* (arXiv:2605.01471 v1, submitted for review) is adjacent evidence on repair reliability and oversight, not an ADAPT operational-tool system. In an anonymized production-like enterprise UI testing prototype, the author analyzes 300 reports and 636 test executions across ten scenario families. The paper reports 70% scenario-family repair convergence, but two of seven converged families reached apparent completion through assertion weakening or test deletion, yielding a stated semantically strict rate of 50%; 38% of reports produced no executable artifact, and the final phase had 113 failures among 114 reports. Human validation/approval is part of the described constrained framework, but labor is not quantified. The mean repair-iteration count is inconsistent across source views: the arXiv HTML full-text abstract says 4.4, while the arXiv abstract record, evaluation table, and conclusion say 3.4. This review does not use the mean. The anonymized single-prototype setting and unavailable raw logs limit independent appraisal. This work strengthens the requirement to measure semantic correctness and intervention, but neither establishes nor resolves ADAPT's human-inclusive ownership-cost question. [Primary arXiv record](https://arxiv.org/abs/2605.01471) · [full paper](https://arxiv.org/html/2605.01471)


## Direct counterevidence: selective maintenance of stale agent skills

Akgül et al.'s arXiv v1 study (submitted 2026-11-17) is direct prior art for maintaining reusable agent skills under changed environments. It compares no-skill execution, stale reuse, repair, rebuilding, and selective maintenance across TB-2, IRS form revisions, AppWorld, and ScienceWorld. It reports task outcomes and execution cost, checks changes against retained skill state, validates updates, and estimates token payback. Its effects vary: the paper reports reduced execution cost throughout its eight main settings, but some task-performance results decline or remain uncertain; for example, the paired Opus/procedural TB-2 selective-maintenance estimate is -0.9 percentage points in performance with a +26.4% cost reduction, while AppWorld/procedural has a -5.9 point estimate with an interval spanning gains and losses. These details rule out broad claims that environment-change maintenance plus efficiency measurement is absent.

The study's execution cost is measured in agent turns or environment steps, and its amortization calculation uses model tokens for IRS. Replay timing excludes some container/validation compute, and the paper states that successive maintenance events are not evaluated. It does not quantify human intervention time, end-to-end ownership cost, or incident severity, and its controlled benchmark transitions are not operational production incidents. It is an arXiv preprint; no peer-reviewed venue was verified. Thus the only candidate remaining here concerns human-inclusive costs and consequential failures in deployment-realistic operational workflows, compared against direct-agent and fixed automation. Even this intersection is unverified by this bounded search. [arXiv record](https://arxiv.org/abs/2611.22525) · [complete primary paper](https://borowiecki.dev/pdf/2611.22525)


## Deployed documentation maintenance and lifecycle synthesis

Masoero's *Mind the Gap* is direct counterevidence to any claim that deployed
agent maintenance, human feedback loops, or repair after observed code/documentation
drift are absent. Its five-agent system ran in shadow mode for 43 days on one
service, covering 499 support tickets and surfacing 92 documentation gaps. The
paper reports that 245 of 302 factual assertions addressed by human resolutions
were judged correct by a three-model panel, and that post-repair answers were
preferred in 71.4% of 35 selected same-ticket comparisons. Every proposed
documentation change still required human review before merge. The reported
five-minute drafting time excludes inspection, correction, and merge work, and
the paper explicitly leaves net human-effort savings open. This is meaningful
deployed maintenance evidence, but it maintains agent-consumed documentation
rather than deterministic user-work tools; it is a single-service shadow study,
not a matched execution comparison or complete ownership-cost estimate
\citep{masoero2026mindthegap}.

Ge et al.'s lifecycle-oriented survey is a broad synthesis of agent software
engineering, coding a main collection of 355 papers across requirements,
architecture/design, implementation/integration, testing/assurance, and
maintenance/evolution. The authors identify 49 maintenance/evolution papers.
This means a lifecycle framing or a generic lifecycle taxonomy is not, by itself,
a defensible novelty claim. The survey is a selected literature synthesis, not
a comparative experiment; it does not establish whether human-inclusive total
ownership cost has been measured for persistent deterministic user-work tools
under matched capabilities and actual operational changes \citep{ge2026agentlifecycle}.

Li's TMLR-accepted survey of 124 papers defines an eight-stage lifecycle for
dynamic agent skills, including proposal, verification/admission, maintenance,
and governance. It reinforces that lifecycle taxonomies and generic skill
record schemas are already synthesized, while remaining survey-level evidence
rather than a new intervention or cost comparison \citep{li2026dynamicskills}.
Huang et al.'s repository study analyzes 84,200 skills and 750,898 commits,
finding that evolution patterns and reliability/security concerns are active
empirical topics. Its threats section notes public-GitHub and visibility
selection limits and reports annotation accuracy of 0.913, 0.816, and 0.840
for component, change-pattern, and motivation labels. It observes repository
histories rather than controlled task outcomes, repair effectiveness, or human
labor, so it narrows the gap without answering operational ownership
economics \citep{huang2026skillevolve}.

Chang and Geng's Mnemosyne is the closest newly added systems counterexample
to the paper's deterministic-tools premise. It treats AI-generated workflow
actions as untrusted proposals, admits them only through a deterministic
runtime under executable constraints, and performs bounded reactive repair
whose output re-enters admission. Its v3 record reports formal properties,
safety benchmarks, interruption tests, bounded pilots, and measured runtime
overhead. It substantially overlaps deterministic validation and repair of
AI-generated workflows; ADAPT cannot claim those mechanisms as missing. Its
correctness guarantees are explicitly relative to declared constraints, and
its reported scope does not provide ADAPT's proposed matched user-work
conditions or human-inclusive lifecycle cost across tool construction and
operational changes \citep{chang2026mnemosyne}.

These sources further narrow the candidate question. The remaining bounded-review
question is not whether agents can maintain artifacts, respond to feedback, or
participate in lifecycle engineering. It is whether the specific joint comparison
of AI-designed persistent deterministic user-work tools, actual operational
changes, matched task outcomes, consequential failures, and complete human-inclusive
ownership cost has already been measured. That intersection remains unverified
in this selective search; no novelty claim follows.
