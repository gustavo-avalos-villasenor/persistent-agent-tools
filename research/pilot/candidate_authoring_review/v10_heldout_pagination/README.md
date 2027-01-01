# V10 held-out pagination authoring design

**Status:** the generic runtime and public toy conformance suite are implemented
under `runtime/`. The authoring evaluation is still in design. No author task has been submitted, no candidate
has been created, and no evaluator or oracle result exists. This does not
advance Phase 4 or constitute a study arm.

## Why this task is held out

The current v6 deterministic runtime has no cursor-pagination operation, and
the v8/v9 candidates reproduce the pre-existing fixed v4/v5 operation catalog.
This packet proposes a new read-only CRM workflow that requires following an
opaque continuation cursor and assembling a complete result. The controlled
change alters only the response-envelope paths, keeping the request and task
semantics fixed. This is distinct from the already exercised identifier rename.

The draft was intended to test whether an AI author can create a deterministic
tool plan from a public API contract, then repair it after an interface change.
Review found that the original schemas pin nearly all plan semantics; the
candidate mainly supplies response paths. As written, the packet tests API
path mapping and a small schema repair, not tool composition or pagination
algorithm design. See `reviewer_critique.md` and the more specific
`generic_ir_redesign.md` requirements. The replacement uses a generic
data-only IR. Its implementation report records toy conformance and pending
review. The proposed exercise does not test runtime LLM-based repair,
causal effectiveness, or human-inclusive cost.

## Planned sequence

1. Redesign the candidate artifact and interpreter as a generic,
   task-independent data-only IR. Independently review the primitive set for
   task-specific shortcuts. Freeze the IR, interpreter source, and this
   protocol before authoring. The evaluator must generate fresh synthetic
   records and retain expected outputs outside the author input.
2. Give the author only a rewritten Stage 1 brief, `public_contract_v1.md`,
   the v1 candidate schema, the interpreter contract, and a blank output
   directory in an isolated workspace. The author returns a deterministic
   candidate program and a resource report. No execution or oracle comparison
   occurs.
3. Hash-freeze the candidate and its authorship report.
4. Only then provide a rewritten Stage 2 brief, `public_contract_v2.md`, the
   v2 candidate schema, and the frozen v1 candidate. Freeze the repair before
   execution.
5. A separate custodian runs both candidates against fresh seeded fixtures,
   exact-output and call-trace checks, stale-contract rejection, and the
   specified failure cases. A separately authored reviewer checks the task
   contract and oracle before expected results are disclosed.

## Author material and custody

Build each stage from an explicit allowlist in a clean workspace. Stage 1
receives the v1 public task, the reviewed grammar and primitive reference,
the v1 capability signature and bounds, and an empty output directory.
Stage 2 receives the v2 public change, the updated identity, and the frozen
v1 candidate. Use new briefs for both stages.

Keep the conformance plans and runner, superseded candidates and briefs,
private evaluator, expected outputs, and all future-stage documents outside
the mounted author workspace. The archive example supplies a worked
pagination plan and would change what the exercise measures. Record the
material hashes at each stage. Before assigning the task, demonstrate that
an author process can access its allowlisted inputs and outputs and cannot
see custodian material through the repository, inherited mounts, or prior
conversation context.

After review and before authoring, use `evaluation_version.py` to record
the approved evaluator, contract, and brief digests. Keep its output and
digest in custody alongside the assigned case manifest. Use
`author_freeze.py` to record the two submissions in order, then run
`evaluate_frozen.py` with both freeze records and the pre-recorded version
and case digests. The version inventory detects byte drift. It does not
by itself attest to the time of commitment or enforce author isolation.

## Preconditions that are not met

- The dedicated A2A thread performs engineering tasks in the shared
  workspace and has seen the worked example. A separate, isolated author
  context remains necessary.
- The current A2A arrangement does not demonstrate OS-enforced isolation of
  the author from the project repository. A prompt saying “do not inspect” is
  not sufficient. Before claiming blind authoring, the author must run with a
  workspace that contains only the public packet and a blank output directory;
  evaluator source, generated fixture seeds, expected outputs, and existing
  candidate catalogs must be inaccessible.
- The current candidate schemas and intended interpreter semantics are
  drafted in `candidate_artifact_schema_v1.json`,
  `candidate_artifact_schema_v2.json`, and `interpreter_contract_v1.md`, but
  the schemas leave too little candidate behavior to test tool composition.
  They are not frozen, implemented, or audited.
- `author_brief_stage1.md` and `author_brief_stage2.md` are superseded drafts;
  rewrite them against the redesigned IR before distribution.
- No fixture server, custodian evaluator, or independent reviewer package has
  been implemented or audited for this task.
- Resource capture must include authoring and repair time/tokens when available,
  plus validation, API-call, runtime, and failure costs. Unknown values remain
  null; no cost or amortization estimate may be inferred from synthetic wall
  time alone.

## Scope boundary

The public API is a local synthetic interface only. It uses no external
service, real customer data, credentials, writes, participants, or production
endpoint. A successful v10 exercise would be a bounded feasibility artifact,
not evidence that the five study arms have parity. Phase 4 remains open and
PARITY-01 remains 0/12 until all arm/workflow cells and independent gates are
addressed.
