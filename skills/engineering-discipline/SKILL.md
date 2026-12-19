---
name: engineering-discipline
description: Use when designing, implementing, refactoring, or reviewing software and engineering workflows, especially when choosing dependencies, abstractions, configuration, testing infrastructure, or process, or when work is becoming more complex than its requirements justify.
---

# Engineering Discipline

**As simple as possible, as complex as necessary.** Prefer the simplest complete, correct, maintainable solution. Complexity earns its place through a current requirement, observed behavior, or concrete risk.

## Principles

| Principle | Apply it as |
| --- | --- |
| KISS | Make the solution straightforward to understand, operate, and change. |
| YAGNI | Build for established needs; defer speculative features and flexibility. |
| DRY | Keep shared knowledge consistent; abstract when responsibilities and reasons to change actually coincide. |
| Occam's razor | Among adequate solutions, prefer fewer unsupported assumptions and moving parts. Let evidence decide. |

Readability takes precedence over brevity. A small diff can hide a large maintenance burden. Necessary prerequisites count as current needs even when the request does not name their implementation.

## Apply during ordinary work

1. **Establish what must remain true.** Use the current request, acceptance criteria, repository rules, supported platforms, and adopted standards. Inspect the affected implementation, callers, tests, and configuration enough to understand consequences. Keep discovery bounded to the decision.
2. **Find the simplest adequate route.** Consider leaving working code alone, deleting obsolete behavior within scope, and reusing existing project capabilities. Prefer suitable platform, standard-library, or installed-dependency support before custom machinery. A maintained new dependency can be simpler overall than owning difficult code; assess its fit and upkeep.
3. **Justify added complexity.** Identify the present need served by an abstraction, dependency, option, wrapper, service, or process. Consider setup, failure modes, portability, operation, and future maintenance. “We may need it later” is insufficient. Preserve straightforward duplication when similar-looking code has different responsibilities or reasons to change.
4. **Make a coherent change.** Keep required behavior and meaningful boundaries. Simplify the affected path without opportunistic rewrites. Preserve error handling, validation, accessibility, concurrency safety, recovery, data integrity, and platform support where applicable. In projects that adopt Rust Coding Standards (RCS), apply their current rules and documented applicability; this skill grants no exceptions or authority.
5. **Verify and stop.** Use checks that could expose a regression in the changed behavior and run required project checks. Scale optional validation and documentation to the actual uncertainty and consequence. Stop when the agreed outcome is complete and sufficiently verified.

Apply the same judgment to engineering ceremony: use existing tools and task records; add a script, checklist, report, workflow stage, or orchestration layer only when it solves a current problem. Retain required project gates. This skill requires no separate approval stage, score, report, or installed companion skill.

When a tradeoff matters, explain the current need, simpler alternative, and reason for the choice in the existing discussion or review. Routine choices need no new artifact.

## Pull requests and independent review

Independent review supplements engineering discipline; it never replaces the implementing agent's responsibility for correctness, testing, and self-review.

- **Review readiness.** Keep pull requests in draft while implementation, testing, and self-review remain incomplete. Mark them ready for review only when genuinely ready for independent evaluation.
- **Reviewer awareness.** When automated reviewers are configured, understand their triggers, availability, usage limits, and costs. Avoid premature, redundant, or unnecessary review requests.
- **Review findings.** Evaluate findings on their merits. Correct legitimate issues and document the reasoning for dismissing findings where appropriate.
- **Review freshness.** When substantive changes invalidate a previous review, obtain another review before merging where available. Request it manually when automatic re-review is not configured.
- **Reviewer availability.** If an optional reviewer is unavailable because of exhausted usage allowances, service outages, licensing restrictions, or other limitations, continue work and inform the operator. Record the review as unavailable rather than passed. Use a suitable alternative reviewer when available and justified.
- **Repository requirements.** Honor established review requirements and merge protections. Do not circumvent mandatory review gates or introduce additional mandatory gates without justification.
- **Reviewer context.** Where supported and beneficial, tailor reviewer instructions to the repository's architecture, coding standards, testing requirements, and known risks.

This skill does not require any particular review provider, paid subscription, automated reviewer, or additional tooling. The absence of optional independent review must not prevent otherwise authorized work from progressing.

See [decision examples](references/decision-examples.md) for a testing lab, Rust boundaries, dependencies, and process. Selected scope-inspection and reuse ideas are adapted from Ponytail; see [upstream attribution](references/upstream-notice.md).
