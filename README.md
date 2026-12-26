# Zevarix Skills

Installable workflows for coding agents.

[![skills.sh](https://skills.sh/b/zevarix/skills)](https://skills.sh/zevarix/skills)
[![Cisco Skill Scanner CI](https://github.com/zevarix/skills/actions/workflows/skill-security.yml/badge.svg?branch=main&event=push)](https://github.com/zevarix/skills/actions/workflows/skill-security.yml)
[![NVIDIA Static Scan](https://github.com/zevarix/skills/actions/workflows/nvidia-static-scan.yml/badge.svg?branch=main&event=push)](https://github.com/zevarix/skills/actions/workflows/nvidia-static-scan.yml)
[![Skill Validation](https://github.com/zevarix/skills/actions/workflows/skill-validation.yml/badge.svg?branch=main&event=push)](https://github.com/zevarix/skills/actions/workflows/skill-validation.yml)

## Product development workflows

Start with Intake to define the goal. Use App Design for UI proposals, Next to move implementation forward, Acceptance Testing to verify the product, and Reflection to carry lessons into the next cycle. Choose the steps that fit your task. Each skill installs independently and grants no project authority.

![Zevarix Skills workflow map showing the five-stage development cycle, two optional work modes, five specialists, and three skills that support the whole cycle.](docs/workflow.svg)

Dashed lines show optional support. Use Focus for one bounded problem or Instant Workflow for small, verifiable steps with ChatGPT Instant or other constrained sessions. Bring in specialists as needed. Engineering Discipline guides decisions, Session Continuity helps you resume work, and Context Efficiency reduces unnecessary reading.

## Engineering Discipline

**As simple as possible, as complex as necessary.** Apply KISS, YAGNI, DRY, and
Occam's razor to implementation and process. Reuse suitable existing capabilities,
justify added machinery with current needs, and preserve complete requirements,
readability, platform support, and adopted standards such as RCS where applicable.

```sh
npx skills add zevarix/skills --skill engineering-discipline --agent codex --copy
```

Try asking, “Use Engineering Discipline to review the proposed testing lab and
identify which complexity is necessary.” The skill works independently and can
be used during Intake, Next, Focus, or Change Self-Review.

To make the principle a project default, add a short rule to the project's
existing agent instructions, within its current ownership and approval rules:

> Apply Engineering Discipline when designing, implementing, and reviewing work.
> Prefer the simplest complete, correct, maintainable solution. Justify added
> complexity with current requirements or concrete risks; preserve adopted
> standards and required checks. Use the skill when available.

Installing a skill makes it available; the adopting project's instructions
establish its default use. No separate report or approval stage is required.
The canonical source lives here; installed copies should be updated from it.

[Read the skill](skills/engineering-discipline/SKILL.md), its
[decision examples](skills/engineering-discipline/references/decision-examples.md),
and [Ponytail attribution](skills/engineering-discipline/references/upstream-notice.md).

## Next Workflow

Use `next` to resume an agreed development task. The workflow guides the agent through making progress, verifying the result, and reporting what remains within the authority you have granted.

Run this from your project directory to install it for Codex.

```sh
npx skills add zevarix/skills --skill next-workflow --agent codex --copy
```

Tell your agent, “Use Next Workflow for this project.” Agree on a task and what a good result looks like. For example, ask it to fix an export bug, then say `next` when you want it to resume. The agent checks the current state, works on the fix, runs the relevant checks, and reports the outcome or the decision it needs from you.

[Read the Next Workflow skill](skills/next-workflow/SKILL.md).

## Instant Workflow

Break complex work into bounded, verifiable turns when execution capabilities are limited. Track progress, park and resume named workstreams, and prepare useful work during connector cooldowns. Use interactive Next controls where supported, with a plain-text fallback.

```sh
npx skills add zevarix/skills --skill instant-workflow --agent codex --copy
```

Try asking, “Make a plan and break it into steps you can accomplish in Instant.” [Read the skill](skills/instant-workflow/SKILL.md).

## Intake Workflow

Turn a user request and design references into a concise brief and observable acceptance criteria.

```sh
npx skills add zevarix/skills --skill intake-workflow --agent codex --copy
```

Try asking, “Intake: establish the outcome and acceptance criteria for this feature.” [Read the skill](skills/intake-workflow/SKILL.md).

## Focus Workflow

Concentrate on a bounded problem and verify a coherent result without losing the overall objective.

```sh
npx skills add zevarix/skills --skill focus-workflow --agent codex --copy
```

Try asking, “Focus on the intermittent save failure.” [Read the skill](skills/focus-workflow/SKILL.md).

## App Design Workflow

Design and refine product-grounded, interactive, implementation-feasible mockups, explore genuinely different concepts, and verify the design before handoff. Choose one primary visual-craft companion for the task: [Impeccable](https://github.com/pbakaus/impeccable) by default for existing apps, dense native or productivity interfaces, design-system alignment and refinement; [Taste Skill](https://github.com/Leonxlnx/taste-skill) for company or marketing websites, web concepts and suitable website redesigns. Honor explicit user/project choices, use only applicable guidance from a vetted installed version or approved snapshot, and check upstream when needed. Use [ImageGen specialists](https://github.com/Leonxlnx/imagegen-skills) when relevant.

Its presentation baseline is a working portable review experience: connected flows, selectable alternatives and feedback capture when choices are being compared, consistent controls, personally inspected rendering, and a tested artifact with a short walkthrough. Coverage scales to the requested design slice, including static concepts when requested.

```sh
npx skills add zevarix/skills --skill app-design-workflow --agent codex --copy
```

Try asking, “Use App Design Workflow to explore three different download workflows and verify the preferred mockup.” [Read the skill](skills/app-design-workflow/SKILL.md).

## Acceptance Testing

Verify each ticket on its merged build, then check how related changes work together once per campaign. Run full application acceptance or release qualification only on explicit request.

For visual reviews, use the [offline screenshot review guide](skills/acceptance-testing/references/screenshot-review.md) and [copyable report template](skills/acceptance-testing/assets/acceptance-report.md.in). Turn Markdown and screenshots into a private HTML gallery. Reviewers can pin comments or draw boxes and return one JSON file. The guide also covers matching feedback to the original evidence and tracking each finding. You can use this supplement in any project without an AI agent. Follow the [standalone quick start](skills/acceptance-testing/references/screenshot-review.md#try-the-example-no-agent-required) to open or regenerate the included [worked example](skills/acceptance-testing/assets/example/review.md).

```sh
npx skills add zevarix/skills --skill acceptance-testing --agent codex --copy
```

Try asking, “Use Acceptance Testing to verify this fix and its direct regressions on the merged build.” [Read the skill](skills/acceptance-testing/SKILL.md).

## Reflection Workflow

Compare delivered results with the intended outcome and capture evidence-backed improvements.

```sh
npx skills add zevarix/skills --skill reflection-workflow --agent codex --copy
```

Try asking, “Reflect on the completed milestone.” [Read the skill](skills/reflection-workflow/SKILL.md).

## Performance and Optimization

Measure slow or resource-heavy software, find the limiting work, and verify improvements on a representative workload.

```sh
npx skills add zevarix/skills --skill performance-optimization --agent codex --copy
```

Try asking, “Use Performance and Optimization to investigate why this operation slows down as the workload grows.” [Read the skill](skills/performance-optimization/SKILL.md).

## Context Efficiency

Measure, audit, benchmark, compare, and safely optimize agent instruction
context (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, Copilot and Cursor rules, and
`SKILL.md` collections) so agents load only the guidance needed for the task at
hand. The workflow optimizes **task-specific governance context** rather than
shrinking root files in isolation, catching context displacement when rules move
from a root file into another mandatory startup document.

Run read-only audits and repeatable `tiktoken` (`o200k_base`) revision
comparisons by default, refactor with progressive disclosure only when
authorized, and verify behavioral preservation with a requirement traceability
matrix and fresh-context checks. Static instruction token counts measure
governance text only; they do not prove billing, subscription usage, reasoning
tokens, tool outputs, or prompt-cache telemetry.

```sh
npx skills add zevarix/skills --skill context-efficiency --agent codex --copy
```

Try asking, “Use Context Efficiency to run a read-only audit of this
repository's agent instructions,” or “Compare our `AGENTS.md` context budget
between `main` and this branch and check for context displacement.”

[Read the skill](skills/context-efficiency/SKILL.md), its
[measurement methodology](skills/context-efficiency/references/measurement-methodology.md),
[progressive disclosure](skills/context-efficiency/references/progressive-disclosure.md),
[behavioral verification](skills/context-efficiency/references/behavioral-verification.md),
and [agent compatibility](skills/context-efficiency/references/agent-compatibility.md)
guides, or run the optional standalone
[measurement CLI](skills/context-efficiency/scripts/context_efficiency.py).

## Formal Verification

Check a precise claim about software behavior. Verify which inputs a function
accepts, what it returns and whether the proof reaches the boundaries that
matter. The skill includes a runnable Rust example with Kani. You can use the
workflow with other verification tools.

```sh
npx skills add zevarix/skills --skill formal-verification --agent codex --copy
```

Try asking, “Prove that our parser accepts an exact fit and rejects a table
that extends past the buffer. Show me how you checked the proof.”

[Read the skill](skills/formal-verification/SKILL.md) or
[try the Kani example](skills/formal-verification/references/kani.md).

## Dependency Maintenance Engineering

Review a Dependabot queue or process updates within your project's existing permissions. The skill checks resolved versions, relevant CI jobs, and any authorized rollout.

```sh
npx skills add zevarix/skills --skill dependency-maintenance-engineering --agent codex --copy
```

Try asking, “Review our Dependabot queue.” See the [workflow and references](skills/dependency-maintenance-engineering/SKILL.md).

## Session Continuity

Save the minimum handoff for unfinished work, then recover it in a fresh session. Use it when a conversation is about to end, important changes exist only in a worktree, or an operation may have completed before its result was confirmed.

```sh
npx skills add zevarix/skills --skill session-continuity --agent codex --copy
```

Try asking, “Use Session Continuity to hand off this unfinished task.” In the fresh session, provide the handoff or point the agent to its local checkpoint and ask it to continue. [Read the Session Continuity skill](skills/session-continuity/SKILL.md).

## Change Self-Review

Review your own patch before you open a pull request, merge, or deliver a change. The skill checks the full candidate against the request and verifies evidence for the behavior that changed.

```sh
npx skills add zevarix/skills --skill change-self-review --agent codex --copy
```

Try asking, “Use Change Self-Review on this branch before I submit it.” [Read the Change Self-Review skill](skills/change-self-review/SKILL.md).

## Technical Instructor

Learn technical subjects through adaptive explanations, practical assignments,
instructional code review, diagnostics, and independent practice exams. Create
clear technical documentation and diagrams grounded in the actual system.
Keep personal curriculum and learning evidence in your own training project.

```sh
npx skills add zevarix/skills --skill technical-instructor --agent codex --copy
```

Try asking, “Use Technical Instructor to review my test-writing exercise and
help me improve it,” or “Explain this application's workflow for new contributors
and document it with a maintainable diagram.” Direct explanations and worked
examples remain available on request.

[Read the skill](skills/technical-instructor/SKILL.md) and its
[documentation and diagram guidance](skills/technical-instructor/references/documentation-and-diagrams.md).

## Skill Sync

Compare a skill installation with a trusted release, preview file differences,
and verify saved updates. Skill Sync is a guided procedure that uses the
host's existing skill manager. It does not run in the background.

```sh
npx skills add zevarix/skills --skill skill-sync --agent codex --copy
```

Try asking, “Use Skill Sync to compare my installed skills with the latest
approved release. Show differences without making changes.”

[Read the skill](skills/skill-sync/SKILL.md) or follow the
[standalone ChatGPT update guide](docs/chatgpt-skill-sync.md).

## Install the collection

Install all skills into a project with:

```sh
npx skills add zevarix/skills --skill '*' --agent codex --copy
```

Browse the collection on [skills.sh](https://skills.sh/zevarix/skills). For ChatGPT surfaces that support standalone skills, download a skill directory with its supporting files and upload it through the Skills page.

## CI checks

Cisco Skill Scanner runs on pull requests and pushes to `main`. It fails the
workflow on medium-or-higher findings.

NVIDIA SkillSpector runs a static scan without an LLM. It reports medium and
lower findings in the workflow summary and fails for high or critical findings,
a blocking risk score, or incomplete analysis.

Skill Validation checks Agent Skills metadata, bundled licenses and relative
Markdown references. It installs the collection in a clean project and checks
that Codex discovers every skill.

For published skills, you can open the Snyk audit on each
[skills.sh listing](https://skills.sh/zevarix/skills). Those reports cover the
version indexed by skills.sh.

## Contributing

When a skill needs executable tooling, start with Rust. Discuss any other language before adding it.

## Sponsorship

You can support ongoing development, maintenance, testing, and documentation
through [GitHub Sponsors](https://github.com/sponsors/zevarix).

## License

[MIT](LICENSE)

