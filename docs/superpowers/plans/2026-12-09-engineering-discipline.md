# Engineering Discipline Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans for native implementation and a fresh whole-change review. Steps use checkboxes for tracking.

**Goal:** Publish and install Engineering Discipline with minimal adoption hooks.

**Architecture:** One portable skill package is canonical in `zevarix/skills`.
Existing workflows carry short optional references; Lyra owns its discovery and
working-methods pointers.

**Tech Stack:** Markdown and YAML; existing Agent Skills validation and scanners.

**Spec:** [Accepted design](../specs/2026-12-09-engineering-discipline-design.md).

## Global Constraints

- Name **Engineering Discipline**, slug `engineering-discipline`, canonical home `zevarix/skills`.
- Preserve complete requirements, adopted standards, project authority, and supported platforms.
- No mandatory report, score, approval stage, companion installation, executable tooling, or dependency on Ponytail.
- Optional references must preserve independently installable workflows.

## Review Focus

- Learning labs: reject speculative setup machinery while exposing useful prerequisites.
- Rust file operations: retain actual invariants and platform behavior.
- Similar code: distinguish shared knowledge from coincidental duplication.
- Dependencies and good existing code: allow a justified library or no redesign.
- Process: preserve required gates without adding routine ceremony.

## Task 1: Author and validate the package

**Files:** Create `skills/engineering-discipline/SKILL.md`, `LICENSE`,
`agents/openai.yaml`, `references/decision-examples.md`, and
`references/upstream-notice.md`.

**Interface:** A standalone skill with no required companion; relative references
resolve within its package.

- [x] Run fresh baseline scenarios without the new skill; retain honest results.
- [x] Write concise instructions, examples covering the review focus, and attribution.
- [ ] Validate metadata, license, local links, and fresh scenario behavior using the saved package.

## Task 2: Adopt and deliver

**Files:** Modify `README.md` and `skills/{intake-workflow,next-workflow,focus-workflow,change-self-review}/SKILL.md`.

**Interface:** Optional companion guidance and an example default rule for existing project instructions.

- [ ] Add installation/adoption guidance and short references without new workflow gates.
- [ ] Self-review the exact diff and obtain a fresh independent review; fix material findings.
- [ ] Publish the candidate and pass existing Skill Validation, Cisco, and NVIDIA checks.
- [ ] Integrate under existing authority and verify the resulting canonical source.
- [ ] Install the new skill and update affected installed workflows; verify content matches source.
- [ ] Verify the separate Lyra discovery/working-methods adoption, then report actual results and remaining gaps.
