# Research Questions and Hypotheses

These are the questions and hypotheses specified in the research handoff. They are prospective research statements, not results or claims supported by the current literature review. The 2026-11-22 Phase 2 update below narrows their interpretation in light of direct selective-skill-maintenance prior art.

## Proposed primary question for the current study draft

Among workflow/change blocks where capability, initial information, and
permissions can be matched, how does an ADAPT-style persistent tool lifecycle
(D) compare with direct general-purpose agent execution (A) in
human-inclusive lifecycle resource burden per oracle-successful task and consequential
failures over repeated use and operational change? D-versus-fixed automation
(B) and D-versus-supplied-maintained tool (C) are key secondary contrasts;
manual execution (M) is an anchor where a comparable interface and task exist.
These contrasts are not eligible until actual arm implementations and
artifact-based parity review support them.

This framing does not predict a positive result. Break-even is estimated only
from observed cost components, and only if both conditions meet a quality and
safety floor specified before confirmatory work. The handoff questions below
remain secondary/exploratory unless a later protocol version assigns them a
confirmatory role. Effect margins and directional hypotheses remain
unresolved pending feasibility evidence and final preregistration. The
synthetic engineering results are not evidence for any of these outcomes.

## Research questions

**RQ1: Cost amortization**

At what execution volume does the total cost of building and maintaining deterministic tools become lower than repeatedly executing a workflow through a general-purpose LLM agent?

**RQ2: Execution performance**

How much can deterministic tool reuse reduce latency, token consumption and computational cost, when task outcomes are independently validated and latency distributions include their long tail?

**RQ3: Reliability**

Does repeated deterministic execution achieve higher task success rates and consistency than repeated agentic execution?

**RQ4: Adaptability**

Can an LLM-based maintenance agent recover from environmental changes while preserving the advantages of deterministic execution?

**RQ5: Reusability and capability accumulation**

Can previously generated tools accelerate the implementation of new but related workflows?

**RQ6: Human intervention**

How much human supervision is required for tool generation, validation, repair and operation?

## Research hypotheses

- **H1:** After a workload-dependent break-even point, persistent deterministic tools reduce total execution costs compared with repeated LLM-driven interaction.
- **H2:** Deterministic execution reduces median latency for stable workflows; report mean and P95 as well so tail regressions are visible. Platform completion labels do not substitute for task-level outcome validation.
- **H3:** Validated deterministic tools provide higher execution consistency for repetitive tasks.
- **H4:** AI-assisted repair reduces recovery time after supported environmental changes compared with manual maintenance, without exceeding a predefined regression-risk threshold.
- **H5:** Reusing an existing tool registry reduces the effort required to automate related workflows.


## Phase 2 narrowing after direct maintenance prior art

Akgül et al. (arXiv:2611.22525 v1) already study stale skill behavior and selective repair/rebuilding under environment changes, measuring task performance, execution turns/steps, regression-sensitive validation, and token payback across four benchmark settings. Therefore RQ1, RQ3, and RQ4 are not novel as general questions about tool amortization, reliability, or environment-change repair.

The unresolved empirical question is narrower and conditional: in deployment-realistic operational workflows, how do human-inclusive ownership costs and consequential failure outcomes compare across persistent agent-designed tools, direct-agent execution, and fixed/supplied automation when task outcomes and permissions are matched? The candidate remains unverified in the bounded search. A study should include authoring, review, monitoring, repair, regression, rollback, and update labor; benchmark-level token or turn measures alone are insufficient.

## 2026-11-23 literature boundary update

The broad “AI designs deterministic tools for AI” framing is contradicted by prior systems for deterministic admission and repair of AI-generated workflow proposals (Mnemosyne), existing dynamic-skill lifecycle synthesis (Li, TMLR 2026), and a large-scale empirical study of repository skill evolution (Huang et al.). These are direct comparisons to discuss, not claims that they answer ADAPT's full proposed study. The potential distinction must be operational and empirical: matched task outcomes and capabilities, consequential failure severity, and itemized human-inclusive ownership cost across actual changes, compared with direct agents and supplied/fixed deterministic automation. Li's surveyed agenda explicitly includes trajectory-aware evaluation; the project must state which trajectory and maintenance measurements extend that agenda. The distinction remains an unverified candidate and may be absorbed by work not yet inspected.
