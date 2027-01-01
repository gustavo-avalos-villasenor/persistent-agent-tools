# Study 2 preregistration draft

**Question.** Do judgments of an AI agent's competence and willingness to delegate depend on
whether people observe a cold first request or a converged (tool-served) request, and does
showing the measured cost trajectory change judgments formed on a cold request?

**Hypotheses.** H4a: competence(cold) < competence(converged). H4b: competence(cold +
trajectory) > competence(cold). H4c: P(delegate) follows converged > cold+trajectory > cold.

**Design.** Online, between-subjects, 3 conditions, random assignment. Stimuli generated from
real pilot runs (make_stimuli.py; frozen hashes recorded at launch).

**DVs.** Competence = mean of items 1-5 (5 reversed). Choice = item 9 (binary).

**Analysis.** Two planned contrasts per DV (H4a, H4b): Welch t-tests on competence; logistic
regression for choice with condition dummies; Bonferroni alpha = .025. Effect sizes with 95% CIs.
Exploratory: moderation by prior AI use.

**Exclusions.** Failed attention check (item 11); completion < 60 s; failed manipulation
check reported as a robustness analysis, not an exclusion.

**Sample.** 120 per condition (power .80 for d = 0.4 and for 40% vs 60%), 360 total.

**Ethics.** Institutional determination required before recruitment; minimal-risk survey;
informed consent; no deception beyond withholding the hypothesis; debrief explains conditions.
