# Engineering Discipline design

## Outcome

Provide a portable engineering skill that helps agents choose the simplest
complete, correct, maintainable solution. The motivating case is an unnecessarily
complex Drupal/Playwright learning lab. The user chose the name
**Engineering Discipline**, slug `engineering-discipline`, and canonical home
`zevarix/skills`.

## Behavior

Combine KISS, YAGNI, DRY, and Occam's razor with selected Ponytail guidance:
inspect the affected scope and reuse suitable existing capabilities. Require a
present need for added machinery. Preserve readable code, meaningful boundaries,
necessary prerequisites, supported platforms, and adopted standards including
RCS where applicable. Apply the same judgment to process and verification.

The skill must allow leaving good code alone, tolerating coincidental duplication,
choosing a justified dependency, and retaining safeguards. It grants no project
authority or exceptions. It introduces no mandatory report, score, approval
stage, companion installation, executable tooling, or dependency on Ponytail.

## Package and adoption

Create `skills/engineering-discipline/` with `SKILL.md`, UI metadata, MIT license,
decision examples, and pinned upstream attribution with the MIT notice. Keep the
main instructions concise; supporting examples are optional reading.

Add README installation and adoption guidance, plus short optional references
in Intake, Next, Focus, and Change Self-Review. Each workflow remains independently
usable. Existing project instructions can make the principle a default. Lyra
receives a discovery entry and a short working-methods pointer, through its own
current governance. Canonical content stays in this repository; installed copies
must match it.

## Acceptance

The package installs independently, all existing repository checks pass, and a
fresh reviewer finds no unresolved material issue. Scenario checks cover both
rejecting speculative machinery and retaining necessary complexity. Report
baseline and forward results honestly; passing examples do not prove universal
behavior. Verify integration and installation before reporting completion.
