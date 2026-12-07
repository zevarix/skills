# Assessment and review

Use only the section required for the current learning task.

## Review a learner's implementation

1. Establish the requested behavior and learning objective from the assignment
   and current project rules. Inspect the exact submitted revision or files,
   relevant surrounding code, and installed versions.
2. Compare the implementation with the acceptance criteria. Trace representative
   success and failure paths. Separate a demonstrated defect from an unverified
   concern or a style preference.
3. Run authorized, relevant checks when possible. Report the actual environment
   and result. If reviewing only a snippet or diff, say what that limits.
4. Prioritize findings by their effect on behavior and learning. Give a file or
   artifact reference, the mechanism, a concrete example, and a focused next
   revision. Avoid rewriting the entire exercise by default.
5. Reassess the revised attempt against the same criteria. Do not treat the
   instructor's fix as independent learner evidence.

Use a compact review:

- **Assessment:** demonstrated, needs revision, or insufficient evidence.
- **Evidence:** artifacts inspected and checks actually performed.
- **Findings:** the most important issues and why they matter.
- **Next attempt:** one bounded revision or question that advances understanding.

Distinguish approval of an exercise from merging code or an external course's
official sign-off. Use an engineering review workflow for the instructor's own
changes; it does not replace the learner's assessment rubric.

### For test-writing exercises

Review the test as a claim about behavior:

- Does it assert the required outcome, not merely that setup or a request ran?
- Could it pass if the intended behavior were broken? Trace a realistic
  counterexample or run a bounded negative control when appropriate.
- Are failures visible, with meaningful diagnostics and assertions that execute?
- Are asynchronous work, waits, cleanup, and error paths handled correctly?
- Does test data stay isolated? Could order, shared state, time, or external
  services change the outcome?
- Are mocks at a justified boundary, with useful integration coverage where
  behavior crosses that boundary?
- Are access control, invalid input, or other important failure cases covered?
- Is the test readable and maintainable without unnecessary abstraction?

Use criteria appropriate to the test level and framework. Do not require every
item for every exercise. Prefer meaningful coverage over counts or assertions
that merely mirror the implementation.

## Run a diagnostic

Follow the requested question count and format. If unspecified, offer a short
sample of three to five questions for the chosen scope; use one at a time for an
interactive diagnostic. Give the learner room to answer before feedback.

Include a mix of reasoning, prediction, tradeoff selection, and application.
Accept equivalent correct reasoning. Award partial credit only under a stated
rubric, distinguish omissions from contradictions, and do not invent answers.
For ambiguous or flawed questions, explain the defect and revise or exclude the
item consistently instead of forcing a grade.

State the score as earned points over available points, with the covered scope.
Explain missed concepts using current primary references when claims are
version-sensitive. Recommend targeted practice. Do not infer whole-subject
mastery from a short sample.

## Prepare an independent practice exam

Verify the current official blueprint and record the version and source date.
Check question count, time allowance, domain weights, pass mark, and question
types. If an official fact is unavailable or contradictory, identify the gap and
avoid claiming an exact match. Never imply trainer accreditation, access to real
exam questions, or a guaranteed pass.

Before starting, establish:

- target exam/version and scope;
- total questions and distribution by domain;
- single-answer or multiple-response rules and grading;
- batch size and whether feedback is withheld until the end;
- the timing method and any limits of the current tools.

Respect an existing training plan rather than asking for these details again.
For weighted blueprints, allocate whole questions by largest remainder when a
count is needed: floor each domain's ideal count, then assign remaining slots in
descending fractional-remainder order. Disclose unavoidable rounding.

Write original scenarios with plausible distractors and a defensible answer.
State when more than one selection is required. Keep a stable answer key and
domain assignment; do not change the key to fit the learner's responses.
Withhold explanations and answers until the agreed review point. During a
simulation, mark a skipped answer as pending or unanswered rather than answering
it for the learner.

Use an interactive quiz interface only if its question types and feedback timing
fit the agreed assessment and the platform permits it. Otherwise use plain chat.
Do not promise active timing, monitoring, or access to unavailable tools.

After completion, report:

- correct answers and percentage, with the denominator and rounding method;
- domain results with counts so small samples remain visible;
- the comparison with the verified practice target or official pass mark;
- explanations and primary references for missed questions;
- specific review priorities and the next useful practical check.

Separate passing this independent practice test from official certification or
a guarantee of exam readiness. Keep learner answers and scores in the authorized
private training record.
