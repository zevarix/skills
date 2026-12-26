# Progressive Disclosure for Agent Instructions

Load this reference when optimizing instruction files (`Optimize` mode) or diagnosing whether a proposed reduction genuinely lowers task context without displacing or weakening requirements.

## Core Principle

Optimize **task-specific governance context**, not root file size in isolation. A smaller root file that forces every routine session to read another large document is context displacement, not an improvement.

## What Stays Immediately Visible vs. Task-Triggered

| Placement | Keep here | Move out of here |
| --- | --- | --- |
| **Always-loaded entry point** (root `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, or `SKILL.md` core) | Hard safety, security, and authorization invariants; universal build/test/branch rules used on almost every task; concise conditional routing triggers naming exact target paths | Long domain runbooks; rare troubleshooting trees; verbose worked examples; subsystem-only checklists; static reference tables |
| **Path-scoped or nested rules** (nested `AGENTS.md`, `.claude/rules/` with `paths:`, `.github/instructions/` with `applyTo:`, `.cursor/rules/` with `globs:`) | Rules that apply whenever editing a specific package, language, API surface, or migration directory | Repository-wide invariants needed before touching that directory |
| **Task-triggered references** (`references/*.md`, `docs/runbooks/*.md`, optional skills) | Detailed step-by-step procedures, schemas, verification rubrics, compatibility matrices, and templates loaded only when a matching task occurs | Safety gates that a task could violate before deciding whether to open the reference |

### Routing Triggers That Actually Work

A relocated rule stays effective only when the entry point gives an unambiguous, low-token trigger:

- State **when** to open the file (concrete task signal, subsystem, or risk).
- Give the **exact relative path** (verified to exist).
- Keep the trigger to **one line**; do not repeat the reference's body in the entry point.
- Keep reference depth at **1–2 hops** from the entry point with **zero circular links**.

## Anti-Patterns to Reject

1. **Context displacement into a mandatory secondary doc.** Shrinking root `AGENTS.md` from 3,000 to 600 tokens while adding `"Before any work, read README.md and docs/ARCHITECTURE.md in full"` leaves routine task context flat or larger. *Check:* compare mandatory startup tokens and routine-task totals before and after.
2. **Fragmenting into many mandatory files.** Splitting one 2,000-token file into eight 250-token files that every task still has to read adds file-read round trips and traversal depth without saving tokens. *Check:* track explicit document reads alongside tokens.
3. **Arbitrary truncation or silent invariant deletion.** Cutting text to hit an arbitrary line or word cap while dropping approval gates, recovery steps, secret-handling constraints, or edge-case rules. *Check:* require full requirement traceability before approving any edit.
4. **Cryptic abbreviations and telegraphic compression.** Rewriting clear prose into dense shorthand (`no-f-push; chk-sec; inv-ok; rel->runbk`) saves few BPE tokens while increasing misinterpretation by both models and humans. Prefer plain, concise sentences.
5. **New governance machinery.** Adding custom build pipelines, template compilers, manifest sync daemons, or extra meta-documentation to maintain instruction files when direct, concise Markdown solves the problem.

## Vendor-Neutral Before / After Examples

### Example 1: Moving a Specialist Runbook Out of Root `AGENTS.md`

**Before** (`acme-service/AGENTS.md` — mixes universal rules with a 200-line release and migration procedure):

```markdown
# Agent Guidelines
- Run `pytest` before opening a PR.
- Never push to `main` or modify production databases without explicit approval.

## Production Release Procedure
[120 lines of tagging, changelog, artifact signing, and rollback steps...]

## Schema Migration Checklist
[95 lines of lock analysis, backfill batching, and verification SQL...]
```

**After** (`acme-service/AGENTS.md` — invariants stay visible; specialist procedures load on demand):

```markdown
# Agent Guidelines
- Run `pytest` before opening a PR.
- Never push to `main`, run releases, or modify production databases without explicit approval.

## Task-Specific Guides
- Cutting a release or rollback: read `docs/release-runbook.md`.
- Changing database schemas or migrations: read `docs/migration-checklist.md`.
```

*Effect:* Routine bug fixes and documentation edits stop paying for 215 lines of release and migration instructions, while the approval gate remains immediately visible and release/migration tasks have an explicit 1-hop path to the full procedure.

### Example 2: Lean Skill Core vs. Optional References

**Before** (`skills/example-auditor/SKILL.md`): Embeds the entire CLI flag reference, output schema, edge-case catalog, and 15 examples directly in `SKILL.md` (3,800 tokens), loaded even for a simple single-file check.

**After** (`skills/example-auditor/SKILL.md`): Keeps frontmatter, safety boundaries, operating modes, and a compact routing table in `SKILL.md` (~950 tokens), linking directly to optional `references/metrics.md` and `references/edge-cases.md`. Simple checks stop at `SKILL.md`; deep comparisons load only the matching reference (depth 1).

### Example 3: Legitimate Root Expansion That Reduces Total Task Context

Sometimes making the root file **slightly larger** reduces total task context:

**Before:** Root `AGENTS.md` (400 tokens) tells every agent `"Read CONTRIBUTING.md for test commands and branch naming"` (`CONTRIBUTING.md` is 2,400 tokens of onboarding prose). Every routine task loads **2,800 tokens** across 2 files.

**After:** Root `AGENTS.md` adds 90 tokens stating the test command and branch naming rule directly, and changes `CONTRIBUTING.md` to an optional link for first-time environment setup. Root grows from 400 to 490 tokens (+22.5%), while routine task context drops from **2,800 to 490 tokens (-82.5%)** and explicit reads drop from 1 to 0.
