---
name: next-workflow
description: Use when a user adopts the Next workflow, or says next or continue to resume an agreed software-development task.
---

# Next Workflow

Treat **Next** as a request to execute the next useful part of agreed work now. The user controls the pace: one request starts one work turn, without scheduling future runs.

## Each work turn

1. **Resume the objective.** Inspect current source, relevant instructions and the affected working state. Reuse settled decisions, approved designs and plans. Keep discovery proportional to the task.
2. **Complete useful work.** Continue existing unfinished work through a substantive, coherent result. Use appropriate engineering skills, including Superpowers when available. Continue while useful authorized work remains feasible in this turn.
3. **Verify and integrate.** Test changed behavior, review the diff, run relevant broader checks and read back consequential remote results. Apply implementation and merge authority already granted for this project. Authority comes from the current user and owning project; this skill grants none.
4. **Report the result.** Briefly state what changed, what actually passed, what remains and the next concrete action. Distinguish local checks from CI, author review from independent review, and technical completion from outstanding human acceptance. Include revisions or links when useful.

For partial work on GitHub, use neutral issue references such as `Refs #123`. Reserve [issue-closing keywords](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue) and automatic closure links for issues whose full acceptance criteria are satisfied. A negated sentence can still contain an active closing instruction; say that remaining work stays open instead. After merging, read back the affected issue states and correct unintended changes.

## Companion workflows

Use these optional skills when available; otherwise apply the same judgment. Do not require installing other skills to complete ordinary work.

- **Intake Workflow:** establish or clarify the objective, references, and observable acceptance criteria. Preserve settled decisions; do not reopen intake on every continuation.
- **Focus Workflow:** concentrate on a bounded defect or highest-value unresolved outcome without losing the overall goal.
- **Engineering Discipline:** choose the simplest complete, maintainable solution; justify added machinery with current needs while preserving required behavior, adopted standards, and project checks.
- **Acceptance Testing:** when the agreed objective is product acceptance, continue the actual product test–fix–retest cycle rather than stopping at individual passing builds or merges.
- **Reflection Workflow:** at a meaningful milestone, compare the actual delivered result against the original objective, identify material gaps, and capture the smallest reusable improvement. Stop when the agreed scope is verified, rather than generating new work by default.
- **Session Continuity:** preserve and reconcile an unfinished workstream at an execution or context boundary.

## Final status

End each work-turn report with **exactly one** visual status line:

| Line | Use when |
| --- | --- |
| 🟢 **NEXT — [concrete next action]** | Authorized work remains. |
| 🟡 **BLOCKED — [missing prerequisite and resolver]** | No further useful authorized work can proceed. |
| ✅ **DONE — [completed scope]** | The agreed scope is complete and verified. |

Example: **🟢 NEXT — Connect the saved-session picker and test reopening a mix.**

A blocked part does not stop independent authorized work. Complete that work before reporting a blocker. A completed commit alone does not complete the agreed scope.

## Boundaries

- Keep workflow machinery outside the product: add no writer locks, ownership lanes, governance files, execution diaries, coordination services, automation or contributor requirements. Protect concurrent work through ordinary inspection and isolated Git work; preserve actual owner rules.
- Treat this skill and Superpowers as optional development aids. Product code, tests, setup instructions and useful contributor-facing designs belong in the application.
- Reconcile an uncertain submission at its owning target before retrying. Report unavailable tools or unrun checks truthfully.
- Continue through existing authorization without routine permission requests. Seek a decision only for a real unresolved choice or authority boundary, such as unapproved spending, credentials, destructive action, deployment or public release.
- Follow the user's latest intent. A request for status or an explanation of the next step authorizes a response, not implementation. Loading this skill alone does not start work or install tools.
