# Assessment and review

Use only the section required for the current task.

## Design an assignment or exercise

Specify before the learner starts:
- the behavior or decision to demonstrate;
- starting state, versions, and constraints;
- observable acceptance criteria, including a meaningful failure case;
- the artifact, explanation, or command output to return.

## Review a learner's implementation

1. Establish the objective and rules from the assignment and project; inspect the exact submitted revision or files, surrounding code, and installed versions.
2. Compare against acceptance criteria and trace representative success and failure paths. Separate demonstrated defects from unverified concerns or style preferences.
3. Run authorized, relevant checks when available, distinguishing static review, user-reported results, and checks actually run (including environment and snippet/diff limits). If tools or artifacts are missing, explain how to gather them; never fabricate evidence. A passing test run alone does not prove assertions test the requirement.
4. Prioritize findings by impact on behavior and learning, giving file/artifact reference, mechanism, concrete example, and one focused revision. Avoid rewriting the exercise by default.
5. Reassess the revised attempt against the same criteria; never treat an instructor fix as independent learner evidence.

Use a compact review structure:
- **Assessment:** demonstrated, needs revision, or insufficient evidence.
- **Evidence:** artifacts inspected and checks actually performed.
- **Findings:** material issues and why they matter.
- **Next attempt:** one bounded revision or question advancing understanding.

Distinguish exercise approval from merging code or official course sign-off. Use an engineering review workflow for the instructor's own changes rather than the learner rubric.

### Test-writing exercises

Evaluate the test as a claim about behavior (scaled to test level and framework; prefer meaningful coverage over counts or assertions mirroring implementation):
- Asserts the required outcome, not merely that setup or a request ran.
- Would fail if the intended behavior broke (trace a counterexample or run a bounded negative control when appropriate).
- Produces visible failures with clear diagnostics and executing assertions.
- Handles async work, waits, cleanup, and error paths properly.
- Isolates test data from ordering, shared state, time, and external services.
- Places mocks at justified boundaries with integration coverage where behavior crosses them.
- Covers access control, invalid input, and important failure cases.
- Stays readable and maintainable without unnecessary abstraction.

## Run a diagnostic

Follow the requested question count and format; if unspecified, offer 3–5 questions (one at a time interactively, waiting before feedback). Mix reasoning, prediction, tradeoff selection, and application. Accept equivalent correct reasoning; award partial credit only under a stated rubric, distinguish omissions from contradictions, and never invent answers. For ambiguous or flawed items, explain the defect and revise or exclude them consistently rather than forcing a grade.

Report earned points over available points with covered scope. Explain missed concepts using current primary references for version-sensitive claims, and recommend targeted practice. A short diagnostic samples its scope; never treat it as a whole-subject mastery or certification-readiness verdict.

## Track subskill evidence

Use an existing authorized tracker or concise in-chat checkpoint. Record task, evidence, assistance, observed misconception, and next small step using evidence-based levels (never average ordinal levels into a mastery percentage, and keep exact quiz scores separate):

| Status | Evidence |
| --- | --- |
| Not assessed | No relevant demonstration yet. |
| Familiar | Supported explanation or recognition; independent use unverified. |
| Practiced with help | Completed with hints, examples, or substantial assistance. |
| Independently demonstrated | At least two successful checks: an unassisted attempt plus a separate recall or transfer check. |
| Transfer demonstrated | Independent use in a different context or edge case, plus a sound explanation of why it works. |

## Prepare an independent practice exam

Verify the current official blueprint (version, source date, question count, time allowance, domain weights, pass mark, question types). Disclose unavailable or contradictory facts without claiming an exact match. Never imply trainer accreditation, access to real exam questions, or a guaranteed pass.

Before starting (without re-asking details already in an existing training plan), establish:
- target exam/version and scope;
- total questions and domain distribution;
- single-answer or multiple-response rules and grading;
- batch size and whether feedback is withheld until the end;
- timing method and current tool limits.

For weighted blueprints, allocate whole questions via largest remainder (floor each domain's ideal count, then assign remaining slots in descending fractional-remainder order) and disclose unavoidable rounding.

Write original scenarios with plausible distractors and a defensible answer. State when multiple selections are required. Keep a stable answer key and domain assignment without altering them to fit responses. Withhold answers/explanations until the agreed review point; mark skipped items pending or unanswered rather than answering them.

Use an interactive quiz interface only when its question types and feedback timing match the agreed assessment and platform permits; otherwise use plain chat. Never promise active timing, monitoring, or unavailable tools.

After completion, report:
- correct answers and percentage with denominator and rounding method;
- per-domain counts so small samples remain visible;
- comparison against the verified practice target or official pass mark;
- explanations and primary references for missed questions;
- review priorities and the next practical check.

Separate passing an independent practice test from official certification or readiness guarantees. Keep learner answers and scores in the authorized private training record.
