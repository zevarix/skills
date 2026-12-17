---
name: instant-workflow
description: Use for bounded step-by-step execution of complex work under limited reasoning, context, tool availability, or execution budgets, or when the user adopts Instant Workflow. Supports interactive progress, workstream forks, and cooldown-aware preparation.
license: MIT
---

# Instant Workflow

Make meaningful, verified progress in small execution turns without weakening engineering standards, project authority, or safety requirements.

## Establish the campaign

Identify the agreed objective, constraints, owning project and observable completion criteria. Decompose the objective into ordered, independently verifiable steps; group related steps into phases when useful. Subdivide difficult steps and combine trivial steps when safe. Identify dependencies, retained decisions and consequential verification gates. Present the plan, progress and next action. A plan grants no execution authority. Distinguish assigned work from examples and externally managed campaigns.

## Each Next turn

Treat `next` as a request to execute the next useful bounded step of the selected campaign.

1. Resolve the active workstream and objective.
2. Inspect only the current instructions, tools and target state needed for this step. Reuse settled decisions, not stale observations as current truth.
3. Perform a coherent unit of authorized work.
4. Independently verify the result where applicable; retain required validation, review, integration and acceptance gates.
5. Report the outcome, evidence, blockers and next action.

Use Next Workflow for ordinary engineering execution when available. Do not report completion merely because a command was submitted, a script was prepared or an agent reported success.

## Adapt to execution constraints

Subdivide oversized steps at meaningful verification boundaries. When a connector is temporarily unavailable, respect the limitation; avoid repeated immediate retries or attempts to circumvent restrictions. Continue independent authorized work, prepare focused scripts, patches, documentation or validation procedures, and validate them locally where feasible. Recheck target state and assumptions before executing prepared work. Distinguish preparation, execution and verified completion. Observed availability windows and cooldowns are empirical, not guaranteed schedules.

Reconcile uncertain external effects at their owning target before retrying. Use Session Continuity when recovery information would otherwise be lost.

## Manage workstreams

Maintain separate campaign names, objectives, completed and remaining steps, next actions, blockers, dependencies and last verified results. Track parent relationships when useful. Allow natural forks for distinct prerequisites, defects and reusable improvements. Distinguish blocking forks, independent forks, improvement forks and externally managed work. Preserve parent progress when switching; child completion does not automatically advance the parent. Park explicitly and resume without reopening settled decisions. A plain `next` resumes the unambiguous active campaign; a named continuation selects that campaign. Ask only when ambiguity materially affects work. Reference-only campaigns grant no execution authority.

## Present progress

End substantive turns with a compact progress summary and next action. When supported, render a functional Next button that submits the appropriate continuation request, including the campaign name when multiple workstreams exist. Show verified counts, progress bars, relevant phase and meaningful blockers. Use a compact selector for active or parked campaigns. Fall back to Markdown and an explicit continuation phrase. Explain material plan changes; do not count preparation as completion of execution. Surface clickable evidence links by default alongside continuation controls: owning issue, PR, CI run, deployment or artifact as applicable. Add a short contextual hint explaining what the user can inspect. Bind validation status to the exact revision and distinguish last observed status from live monitoring. See [progress and navigation](references/progress-and-navigation.md) and [worked examples](references/worked-examples.md).

## Boundaries

Respect current user authorization and owning project instructions. Do not bypass platform limits, authentication, permissions or approval gates. Do not introduce product-side orchestration infrastructure merely to track conversational work. Use existing task records and ordinary workspace isolation. Preserve unrelated work and established functionality. Do not start background work or schedule future execution merely because a campaign remains unfinished. Stop when the agreed outcome is verified. Apply Engineering Discipline to keep the workflow simple.

## Qualify capabilities empirically

Distinguish known capability, available connector, authenticated connector, authorized operation, proven successful execution, explicit provider failure and unattempted execution. A missing tool result is not proof of a connector failure, and an unavailable reasoning escalation is not proof that remote engineering cannot proceed. Qualify by attempting a harmless bounded operation and recording the result, not by trusting the selected model label. Distinguish suspected cooldowns from confirmed limits; request explicit connector selection when necessary; stop repetitive continuation loops that produce no execution evidence; offer useful offline preparation; batch coherent remote operations into bounded scripts where appropriate; escalate reasoning temporarily when available and genuinely beneficial; and support portable execution handoffs to another qualified agent or provider when this session cannot execute.

## Recover across sessions

Preserve workstream hierarchy and progress, exact revisions and evidence, decisions and delegated authority, pending effects, current gates, next safe action, and required connectors and execution environments. Recover through Session Continuity where available rather than inventing a parallel checkpoint system. A handoff retains the active workstream, exact next action, connector requirements and unresolved gates so a fresh session — or a different agent — can continue without re-deriving settled decisions.

## Dogfood and qualify

Use this workflow while developing it. Judge a session on four separate dimensions: reasoning quality, engineering initiative, successful tool execution, and persistence across turns; strength in one does not imply the others. Preliminary observation (five Instant conversations in one day: two mostly ineffective, two surprisingly strong, one exceptionally strong until tool execution stopped) is observational evidence only, not proof of model routing or any backend mechanism. To qualify repeatably: run the same bounded campaign shape across several fresh conversations, score each dimension per conversation, and compare within-conversation consistency against between-conversation variability before drawing conclusions about a tier or provider.
