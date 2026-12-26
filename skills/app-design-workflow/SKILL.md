---
name: app-design-workflow
description: Use when designing, redesigning, reviewing, or exploring application interfaces, interactive mockups, native or web app workflows, or genuinely distinct UI concepts, including when a product needs a design-ready handoff before implementation.
license: MIT
---

# App Design Workflow

Turn a product objective into a coherent, verified, implementation-feasible design.

## Authority and boundaries

- **Proposals, not product evidence:** Mockups never prove the real product works, establish native acceptance, grant implementation/release authority, or authorize app edits.
- **No granted permissions:** Owner and repository govern authority; this skill never authorizes installing software, running external scripts/hooks, changing config, transmitting data, or bypassing controls.
- **Intake and continuity:** Use Intake Workflow when available for outcome, users, workflow, platforms, requirements, references, completion criteria, and unresolved decisions. Reuse settled choices, act within delegated authority, recommend directions with trade-offs, ask only consequential retained decisions, and preserve chosen directions unless reopened.

## Visual-craft companions

Choose one primary companion (honoring explicit user/project choice):

- **Default to [Impeccable](https://github.com/pbakaus/impeccable)** for existing apps, dense native/productivity workflows, design-system alignment, and refinement.
- **Choose [Taste](https://github.com/Leonxlnx/taste-skill)** for company/marketing websites, web concepts, and suitable website redesigns (not limited to greenfield).
- **ImageGen and specialists:** For explicitly requested image concepts, mobile imagery, brand kits, or image-to-code, add the current specialist from [imagegen-skills](https://github.com/Leonxlnx/imagegen-skills) (resolve paths from snapshot/upstream; never replaces primary craft or working interactions). Add other specialists when earned.
- **Vetted loading and provenance:** Use trusted read-only sources and a vetted installed version or approved snapshot after inspecting instructions/tooling. Load only entry and task-applicable modes/checks (no overlapping full packs); reconcile scoped complementary guidance with the primary companion and requirements. Record companion, source, version/revision, checks, adaptations, and limits proportionally; check upstream only on request or uncertainty and never call an unverified snapshot "latest."
- **Fit, context files, and fallback:** Preserve requirements, design systems, accessibility, native conventions, supported controls, and real-task density (marketing heroes, decorative effects, and browser-only patterns are not universal app needs); companion checks supplement independent verification. Reuse existing context/paths; resolve `PRODUCT.md`, `DESIGN.md`, and `.impeccable/` from the snapshot without auto-creating, overwriting, or committing them. Use approved verification tools; if unavailable, substitute only within delegated authority and explicit choice, else continue safe provisional design, report the gap, and leave affected checks incomplete.

## Product grounding, data, and feasibility

- **Inspect reality:** Review current app/screenshots, requirements, design system, framework/dependency versions, component APIs, and implementations; run the app when authorized and separate observed behavior from proposals.
- **Redesign coverage:** Inventory real destinations, leaf views (saved views, dialogs, pickers), overlays, and states from source and rendered behavior; map every workflow, verify reachability and focus/return for leaf views (parent access alone is insufficient), and flag partial/excluded coverage. Never confuse concept counts with screen counts or treat simulated data/effects as production logic.
- **States and data:** Cover entry, actions, feedback, persistence, interruption, loading, empty, validation/error, disabled, failure, partial/recovery, and terminal states. Verify counts, totals, IDs, and metrics against authoritative sources with provenance; label fixtures/empty targets clearly and never present fixtures, estimates, or simulated progress as facts. Share only sanitized samples.
- **Feasibility:** Map controls/behaviors as **Existing**, **Composition** (existing primitives), **Extension** (needs engineering: gap, mechanism, validation), or **Unverified** (investigate/qualify first). New components may be proposed; browser behavior never proves native support; never silently add dependencies.

## Core UI craft and routine reviews

Routine critiques, spacing/typography fixes, single-component updates, and navigation reviews stop here without extra screens, review toolbars, or handoff packets:

- **Ownership and consistency:** Own the design direction. Keep navigation shell, tokens, repeated controls, and patterns coherent; vary screens for task content, not forced novelty. Reuse established themes/tokens or propose changes explicitly.
- **Hierarchy and accessibility:** Establish hierarchy, typography, spacing, density, accessible contrast, keyboard focus, motion discipline, and light/dark support where applicable. Make the smallest supported layout usable before calling larger renders ready.
- **Control alignment:** Align neighboring inputs, selects, buttons, and segmented controls to shared outer height (borders/padding included) and baseline per row; prevent flex shrink on action labels/targets and preserve compact sizes for table actions, pagination, or chips. For native web controls (`<select>` in Safari/WebKit), check `getBoundingClientRect()` and painted borders, baselines, and arrows at normal and enlarged zoom while preserving accessible name, visible arrow, focus ring, and keyboard/pointer operation; report Playwright WebKit separately from target-OS Safari.
- **Accent versus status:** Keep brand/accent hues distinct from error, warning, success, and info states; convey status with icons and labels, never color alone.
- **Selection geometry:** Keep linear navigation rails straight-ended (never curl with rounded corners; separate or adjust geometry). Use a coherent surface and full border for selected cards, rows, and choices; preserve rounding elsewhere and inspect default, hover, focus, and selected states.

## Verification discipline

Report separate evidence for **Data/product**, **Structure**, **Rendering** (personally inspect smallest and larger renders, themes, and states — never merely capture screenshots), **Interaction**, **Feasibility**, and **Visual craft**. Distinguish passed, failed, and not-tested checks; command output, screenshots, or builder reports alone are insufficient. After failed repair, diagnose cause, change approach, and retest the fix and neighbors while keeping settled decisions.

## Optional specialist references

Load **only when needed**:

| Load only when | Reference |
| --- | --- |
| Builder briefs, distinct concepts, additive appearance/theme contracts, or interactive prototypes with review controls and feedback export | [Brief, concepts, and prototypes](references/brief-and-review.md) |
| Full visual/accessibility/WebKit checks, Refinement Records, broad destination tables, build-vs-concept reviews, or handoffs | [Verification, mapping, and handoff](references/verification-and-handoff.md) |
| Behavioral evaluation cases when testing this skill | [Behavioral evaluation cases](references/evaluation-cases.md) |

## Attribution

The independent build/refine loop and structural comparison draw on practices contributed by Wren and shared by Peder. Impeccable is maintained by Paul Bakaus; Taste and imagegen-skills are maintained by Leonxlnx. Each companion retains its own license. This independently written workflow does not vendor those skills or import private briefs or service-specific commands.
