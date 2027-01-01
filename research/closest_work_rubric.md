# Proximity rubric for the closest-work shortlist

## Method

This is a qualitative, source-bounded comparison, not a bibliometric ranking.
Each of the six dimensions uses the same ordinal scale: **0** = no support identified in
the inspected source; **1** = partial, adjacent, or conditional support;
**2** = direct and central support. A 0 records only what was not established
by the inspected source; it is not evidence of absence elsewhere. The table
includes peer-reviewed work, preprints, and one explicitly labeled
practitioner experiment. Scores synthesize the literature review and matrix. The total (0--12) is a sorting aid, not a measure of scientific similarity; it
sums the six criteria. Sensitivity analyses state explicitly which dimensions
receive extra weight.

| Work | AI-designed tool/skill | Deterministic execution | Persistent reuse | Maintenance/repair | Lifecycle cost | Artifact conformance/regression | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| SkillCraft | 2 | 2 | 2 | 1 | 1 | 2 | 10 |
| EvolveTool-Bench | 2 | 2 | 2 | 1 | 0 | 2 | 9 |
| CLI-Anything | 2 | 2 | 2 | 1 | 0 | 2 | 9 |
| GUI vs. CLI | 1 | 1 | 2 | 1 | 1 | 1 | 7 |
| LATM | 2 | 2 | 2 | 0 | 2 | 0 | 8 |
| Voyager | 2 | 2 | 2 | 1 | 0 | 1 | 8 |
| Skill-Pro | 2 | 0 | 2 | 2 | 1 | 1 | 8 |
| When Agent Skills Go Stale | 1 | 0 | 2 | 2 | 1 | 1 | 7 |
| AFTER (close alternate) | 1 | 0 | 2 | 1 | 1 | 0 | 5 |
| SPEM (close alternate) | 1 | 0 | 2 | 0 | 1 | 0 | 4 |
| System Optimizations for Cost-Efficient Agent Harnesses | 0 | 1 | 1 | 0 | 1 | 1 | 4 |
| Are Harnesses Worth the Cost? (practitioner report) | 0 | 1 | 0 | 0 | 1 | 2 | 4 |
| SkillRevise | 1 | 0 | 1 | 2 | 1 | 1 | 6 |
| CoEvoSkills | 2 | 0 | 2 | 2 | 1 | 2 | 9 |
| EvoSkill-GUI | 2 | 0 | 2 | 2 | 1 | 1 | 8 |
| ECLAIR | 1 | 0 | 1 | 1 | 1 | 1 | 5 |
| Agentic Compilation | 2 | 2 | 1 | 1 | 2 | 1 | 9 |
| A Decade in a Day (ANIS) | 2 | 2 | 2 | 0 | 1 | 2 | 9 |
| From Imperative to Declarative (DMI) | 1 | 2 | 2 | 1 | 1 | 1 | 8 |
| DroidTool | 2 | 2 | 2 | 2 | 1 | 2 | 11 |
| When to Compile (PACE) | 1 | 2 | 2 | 1 | 2 | 1 | 9 |
| PhoneCLI | 1 | 2 | 2 | 1 | 1 | 1 | 8 |
| AutoRPA | 2 | 2 | 2 | 1 | 2 | 2 | 11 |
| TraceCompiler | 2 | 2 | 2 | 1 | 1 | 2 | 10 |
| ActionEngine | 2 | 2 | 2 | 2 | 2 | 1 | 11 |
| ReTrace | 2 | 2 | 2 | 1 | 2 | 1 | 10 |
| Progressive Crystallization | 2 | 2 | 2 | 2 | 1 | 2 | 11 |
| FlashScript | 2 | 2 | 2 | 0 | 1 | 2 | 9 |
| SKILL-DISCO | 2 | 2 | 2 | 0 | 1 | 2 | 9 |

## Score notes

- **SkillCraft:** Agents compose, validate, persist, and reuse executable
  code skills; it measures model cost and tokens. Runtime/output validation
  earns a direct conformance score, while failure-triggered reconstruction is
  only partial maintenance. Its cost analysis omits full ownership costs.
- **Progressive Crystallization:** Direct production-lifecycle prior art for
  capturing agent traces as reusable playbooks, evidence-gated promotion to
  deterministic execution, generated acceptance tests, and automatic
  demotion after failures or regression. Its single-system report observes a
  70%+ per-incident cost decrease alongside growth in deterministic execution,
  but it is uncontrolled, provides no human labor decomposition or matched
  total ownership cost, and does not isolate causality. Its broad
  safety/generalization claims exceed its single-domain evidence.
- **ReTrace:** Directly distills SOPs plus agent reasoning/traces into reusable
  planner-free operational workflows. It reports completion, runtime/task
  costs, and a break-even estimate, and tests repairs from labeled training
  failures, so it scores strongly on the mechanism and partial lifecycle-cost
  dimensions. Its estimated internal payback transfers a construction cost
  from a public benchmark; it does not count human build/review labor or
  longitudinal repair after actual SOP/tool changes. Static checks do not
  establish that recovered decision rules are correct. On the internal set,
  platform completion is not consistently corroborated by tool outcomes: the
  paper reports 184 agent runs marked successful despite an outcome stating
  the goal was not achieved, plus 454 missing outcome fields. ReTrace also
  lowers median but raises mean completion time, illustrating the importance
  of tail and failure handling. Treat results as a preprint's setup-specific
  evidence, not production reliability proof.
- **EvolveTool-Bench:** Agents create executable tools that persist, are
  reused, composed, and regression-tested with held-out conformance and audit
  traces. Its audit schema is proposed for post-deployment monitoring, a substantial
  observability contribution captured under conformance/regression. It does
  not measure lifecycle economics, construction/maintenance labor, or full tool
  ownership cost, and it does not evaluate autonomous repair after real upstream
  changes; therefore it receives no lifecycle-cost points. The
  empirical pilot is small and single-model; its API-orchestration session is
  excluded from verified task-completion analysis pending complete verifiers.
- **CLI-Anything:** Coding agents inspect application backends and construct stateful, machine-readable CLI harnesses with deterministic feedback, real-backend execution, tests, generated skills, and distribution. Its case studies establish the architecture as existing prior art. The repository includes regression-oriented tests for a live adapter, but the paper does not measure harness construction labor, maintenance after upstream changes, or lifecycle break-even economics. Catalog/case-study evidence is not a controlled reliability or cost comparison.
- **System Optimizations for Cost-Efficient Agent Harnesses:** Measures recurring cost effects from changes to fixed off-the-shelf harnesses and provides a reusable interposition platform. It does not generate persistent application-specific workflow tools or measure their construction, maintenance, or human lifecycle cost. The arXiv preprint uses 100 software-engineering and 100 OfficeQA tasks; combined optimizations average 0.77 cost and 0.97 accuracy ratios.
- **Are Harnesses Worth the Cost?:** A practitioner experiment with a human-authored deterministic behavioral harness and independent acceptance tests. It directly measures per-run cost and outcomes but not construction/maintenance labor or generated-tool reuse. The report is not peer-reviewed, covers one service with ten runs per condition, and the author is the founder of the harness vendor used in the experiment.
- **GUI vs. CLI:** Compares screen-only agents with agents using a pre-existing
  CLI-Anything skill layer on matched tasks with executable final-state checks;
  verifier-guided skill patches diagnose coverage failures. It measures
  per-task wall-clock time, but not agent-driven skill creation, production
  maintenance, or total ownership cost. The patched-skill results use
  verifier information and are an upper-bound diagnostic, not a deployable
  baseline. GUI and CLI-leading conditions use different models.
- **LATM:** Generated Python utilities, executable code, caching, and explicit
  amortization are direct matches. The inspected work does not establish an
  environmental repair lifecycle or held-out tool conformance/regression.
- **Voyager:** Generated executable programs are stored and reused, with
  feedback-driven refinement. Its paper does not give an ADAPT-like lifecycle
  cost model or a general artifact-conformance protocol.
- **When Agent Skills Go Stale:** Persistent procedural state is maintained
  across controlled changes; selective checks repair, validate, and rebuild
  it. The source estimates token payback in tax-form conditions, but does not
  establish deterministic software execution. Validation is part of its
  maintenance procedure, not an independent generated-tool conformance suite.
- **Skill-Pro:** Learns, verifies, maintains, and reuses procedural skills.
  Primitive actions remain LLM-generated, so deterministic execution is not
  established. It evaluates memory compression and performance, not lifecycle
  ownership cost or held-out software-tool contracts.
- **SkillRevise:** Revises initially authored procedural skills using bounded
  execution traces and verifier feedback, then keeps the best observed
  candidate. This is direct evidence for skill-level repair/refinement, but
  the artifacts remain LLM-guiding procedures rather than deterministic
  software tools; it does not study upstream application changes or ownership
  economics. Its six-dimension total is 6; it remains outside the
  mechanism-focused top-five set.
- **CoEvoSkills:** Co-evolves multi-file procedural skill packages with a
  separate surrogate verifier and escalation to a ground-truth oracle. This is
  strong prior art for iterative skill construction and verifier feedback, but
  not deterministic application software. Its reported verification cycles
  are process counts, not full monetary or human ownership cost; the paper
  documents cases where surrogate verification diverges from the oracle.
- **EvoSkill-GUI:** Revises structured GUI skill packages after failed
  rollouts, reuses them across related tasks, and measures token use against a
  repeated-sampling baseline. The artifact remains model-executed GUI guidance;
  the paper lacks a formal verifier veto and real-world ownership labor.
  It directly weakens any broad claim that deployment-time GUI skill evolution
  and reuse are unstudied.
- **ECLAIR:** A multimodal-FM enterprise-workflow system with preliminary
  GUI execution and self-monitoring results, accompanied by case studies of
  RPA setup and maintenance burdens. This is useful baseline evidence, but
  ECLAIR does not create deterministic persistent application tools, and its
  enterprise cost evidence is retrospective for RPA rather than a controlled
  lifecycle-cost evaluation of ECLAIR.
- **From Imperative to Declarative (DMI):** A deterministic declarative
  abstraction over Windows UI Automation reduces low-level GUI interaction
  steps and reports improved task outcomes. It is a fixed, researcher-built
  interface layer, not an AI-generated workflow-tool library. Per-app setup
  includes under three hours automated modeling plus about 1.5 person-days
  manual configuration; its topology is version-specific. No post-update repair
  or full lifecycle break-even is measured.
- **A Decade in a Day (ANIS):** Synthesizes persistent application-facing
  atomic commands, deterministic readback, and validated goal-level compositions;
  this is direct tool/interface generation and reuse, and artifact checks are
  central. It analyzes historical interface change but does not repair or
  maintain generated interfaces after upstream updates, so maintenance is 0.
  It reports generation wall time and runtime token costs, partial lifecycle
  economics only; it does not report full ownership cost or break-even.
- **Agentic Compilation:** Direct prior art for compiling intent and sanitized
  DOM into deterministic browser workflows, with explicit per-compilation and
  repeated-run inference-cost estimates. It narrows novelty for workflow
  compilation and inference amortization. Its internal three-modality
  benchmark omits compilation labor, human patch time, real upstream-change
  frequency, regression, and total ownership cost; proprietary DOMs limit
  replication. Lazy selector healing is described, but no longitudinal
  evidence supports the asserted low recompilation rate.
- **AFTER:** Persistent skills are refined and transferred; its benchmark
  evaluates task quality rather than deterministic software or artifact
  conformance. Its cost evidence is partial for lifecycle economics.
- **SPEM:** Stores and composes reusable procedural memory and evaluates
  efficiency. The inspected source does not establish generated deterministic
  software, change repair, or tool conformance.

- **DroidTool:** Direct prior art for persistent generated application-state
  functions, deterministic execution, relational executable tests, iterative
  repair, and registration for agent use. Its functions rely on human-authored
  developer documents and accessible Android app state. It does not measure
  document/tool authoring labor, maintenance after real upstream changes,
  deployment governance, or full ownership cost; test pass does not establish
  broad production correctness.
- **PACE (When to Compile):** Directly measures compilation and serving token
  costs, failed attempts, per-use payback, and online compilation decisions
  under unknown reuse and drift. It excludes human labor, latency, device use,
  and program-maintenance effort. Its cost guarantee is conditional on action
  cost bounds and does not guarantee task correctness; recorded-arrival results
  are simulations, while live GUI evaluation does not run the full online policy.
- **PhoneCLI:** Compiles mobile navigation into deterministic replay commands
  without app-internal APIs, reuses them at zero VLM cost, and falls back on
  uncovered/failing paths. It is direct prior art for navigation compilation,
  but not full task-specific business-tool synthesis. App-update maintenance,
  offline human effort, and ownership break-even are not evaluated.

- **AutoRPA:** Synthesizes reusable GUI automation code from ReAct traces,
  performs iterative verification/repair, and reports one-time build token
  costs with an approximate four-task token payback. It is direct generation,
  deterministic execution, reuse, repair, conformance, and partial lifecycle
  economics prior art. The payback is task/model-specific and excludes human
  setup and real post-deployment maintenance; task construction requires
  multiple same-type examples, reward, and accessibility/DOM support.
- **FlashScript:** Compiles successful agent sessions into parameterized neuro-symbolic programs, localizing remaining model judgment into typed calls. Reports repeated-call consistency, token/runtime reductions, and same-template generalization on one WorkBench benchmark. A separate coding agent writes each artifact from a selected trajectory and instructions; this construction effort is excluded from per-run savings. It is strong prior art for generated executable workflows and efficiency, but preliminary, single-model, and without lifecycle evidence.
- **SKILL-DISCO:** Formalizes reusable skills as parameterized control-flow subgraphs and compiles them into executable, verifiable skills in FSM-defined settings. It strengthens trace-compilation and skill-reuse prior art, but does not evaluate external application updates or full ownership cost.
- **TraceCompiler:** Compiles noisy tool traces into mostly deterministic
  workflows using auditable argument-level dependencies, residual LLM choices,
  and selective abstention. It measures call reduction but explicitly not
  offline build cost or net efficiency. It lacks versioning, invalidation,
  contract monitoring, and drift repair; its out-of-sample execution and
  reproducibility evidence are limited. It weakens broad compilation and
  abstention novelty without resolving lifecycle economics.

## Selection and sensitivity

The rubric contains 29 candidates. The highest score is 11/12, shared by ActionEngine, DroidTool, AutoRPA, Progressive Crystallization. The equal-weight cutoff is 10; seven works meet or exceed it after ties (ReTrace, SkillCraft, DroidTool, AutoRPA, TraceCompiler, ActionEngine, Progressive Crystallization), so the five-place shortlist has a boundary tie. FlashScript and SKILL-DISCO score 9/12 and remain additional close trace-compilation comparators. Scores remain a qualitative source-bounded aid.

Reuse-weighted sensitivity (doubling that dimension) gives a cutoff of 12; seven works meet or exceed it: ReTrace, ActionEngine, DroidTool, AutoRPA, TraceCompiler, SkillCraft, Progressive Crystallization. The five-place shortlist has a boundary tie.

Maintenance-weighted sensitivity (doubling that dimension) gives a cutoff of 11; eight works meet or exceed it: ReTrace, ActionEngine, DroidTool, AutoRPA, TraceCompiler, SkillCraft, CoEvoSkills, Progressive Crystallization. The five-place shortlist has a boundary tie.

## Interpretation and limits

The six dimensions keep lifecycle economics separate from conformance/regression.
FlashScript, ReTrace, AutoRPA, and PACE report workflow/tool construction or serving costs
and payback, but no source in this rubric establishes complete human ownership
economics under actual upstream releases. ReTrace's estimated enterprise
payback transfers a public-benchmark build estimate and its repair uses labeled
training failures; it does not measure human build/review labor or longitudinal
actual-change maintenance. ActionEngine's Patcher repairs shared memory, but
its evaluation disables patching and does not measure longitudinal release
maintenance. These scores do not establish that the residual question is novel.

Ylä-Kujala et al. and Zhang et al. are retained as supporting organizational/lifecycle comparators rather than ranked as generated-tool mechanism candidates: both are conventional-RPA studies and do not evaluate AI-generated reusable tool systems. The former provides labor-inclusive investment appraisal in one preliminary case; it is not evidence about actual-change maintenance effects.

This rubric includes ActionEngine, CLI-Anything, ANIS, DroidTool, AutoRPA,
Progressive Crystallization, ReTrace, FlashScript, and SKILL-DISCO as direct
interface/tool-synthesis or trace-compiled skill prior art. Malik’s companion
incident-operations architecture is tracked in the matrix but excluded because
it does not establish agent-generated deterministic tool synthesis; its
reliability claims also lack enough disclosed evaluation detail for
rubric-based cost/effectiveness comparison. TraceCompiler and Agentic
Compilation are workflow-compilation prior art; DMI and PhoneCLI are
deterministic UI-layer comparators; PACE and harness-cost studies are economic
comparators. DroidTool, AutoRPA, and ActionEngine tie for the highest
score. ReTrace produces a boundary tie under equal-, reuse-, and maintenance-
weighted five-place selection. These
ordinal summaries do not establish novelty or bibliometric similarity.
*When Agent Skills Go Stale* remains a central counterexample to broad claims
about maintenance or payback. OSWorld-Human and MCPWorld are focused
modality/efficiency sources outside this combined generated-tool mechanism
rubric. BigBag, DepRepair, FAVA, AuthorizationBench, WebArena, and OSWorld
also remain important focused sources. ReTrace joins the central operational
workflow prior-art set. The ranking is limited to inspected candidates
and does not imply that unsearched work is less similar. Search and
access limits remain in `search_log.md`; no absence claim or novelty conclusion
follows.
