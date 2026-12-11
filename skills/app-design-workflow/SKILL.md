---
name: app-design-workflow
description: Use when designing, redesigning, reviewing, or exploring application interfaces, interactive mockups, native or web app workflows, or genuinely distinct UI concepts, including when a product needs a design-ready handoff before implementation.
license: MIT
---

# App Design Workflow

Turn a product objective into a coherent, verified, implementation-feasible design. A mockup is a proposal, not evidence that the actual product works. The current product owner and repository govern decisions and authority; this skill grants no additional permissions.

## 1. Establish the objective and choose visual-craft guidance

Use Intake Workflow when available to establish the user outcome, target users, workflow, supported platforms, requirements, reference designs, completion criteria, and unresolved decisions. Reuse settled choices; ask only about consequential unresolved decisions. Proceed within delegated design authority.

Select one primary visual-craft companion for the current task, honoring an explicit user or project choice:

- Default to [Impeccable](https://github.com/pbakaus/impeccable) for existing application interfaces, dense native or productivity workflows, design-system alignment and iterative refinement.
- Choose [Taste](https://github.com/Leonxlnx/taste-skill) for company or marketing websites, web concepts and suitable website redesigns. Evaluate fit for the actual task; Taste is not limited to greenfield work.

Use a vetted installed version or an approved coherent snapshot. Read its entry and only the modes, references and checks applicable to the task; do not load overlapping full companion packs by default. Add narrowly scoped complementary guidance when a specific need earns it, reconciling conflicts with the primary companion and the target's requirements. Record the selected companion, source, available version/revision, applied checks, material adaptations and limits proportionally in the existing brief or verification evidence. Check official upstream when requested or when material version/API uncertainty requires it; a fresh network fetch is not required on every design run. Do not describe an unverified snapshot as latest.

Apply the selected guidance to typography, spacing, hierarchy, color, copy, interaction and visual verification. Preserve product requirements, established design systems, accessibility, native conventions and supported controls. For native or productivity apps, adapt to real tasks and useful density; marketing heroes, full-screen sections, decorative effects and browser-specific implementations are not universal app requirements. Companion checks supplement the independent rendering, interaction and feasibility verification below.

Reuse existing product/design context and approved artifact locations. Impeccable's conventions include `PRODUCT.md`, `DESIGN.md` and `.impeccable/` outputs; resolve the applicable paths from the selected snapshot. Do not automatically create or commit context files or output directories, or overwrite existing records, merely because a companion suggests them. Any needed writes remain subject to the task's scope and existing authority.

For explicitly requested image-based concepts, mobile screen imagery, brand kits, or image-to-code work, use the relevant specialist from [imagegen-skills](https://github.com/Leonxlnx/imagegen-skills). This is an additional task-specific companion, not a replacement for the primary visual-craft guidance or for working interactions. Resolve skill names and locations from the approved snapshot or upstream when needed; do not assume former paths remain valid. Other design specialists may be used when a specific need earns them.

Resolve external guidance through trusted read-only sources and inspect external instructions and tooling before use. This skill does not authorize installing software, running external scripts or hooks, changing project configuration, transmitting product data, or bypassing controls. Use approved verification tools and equivalents. If the selected guidance cannot be used, choose another suitable companion only within delegated authority and any explicit user/project choice; otherwise continue safe discovery or provisional design, report the gap, and leave the affected companion checks incomplete.

## 2. Ground the design in the product

Inspect the current application or representative screenshots, owning requirements, design system, actual framework and dependency versions, component APIs and implementations. Run the actual app when available and authorized. Distinguish observed behavior from proposals.

For a redesign, enumerate the actual navigation destinations, important detail views, overlays and meaningful states from current product source and rendered behavior. Map every existing workflow to the proposed design; explicitly identify partial or excluded coverage. Do not mistake the number of alternative concepts for the number of product screens. Preserve real behavior when handing an approved mockup to implementation; its synthetic data and simulated effects are not production logic.

Identify the workflow's beginning, decisions, actions, feedback, persistence, interruption, partial completion and true terminal states. Verify factual counts, totals, IDs and metrics against authoritative sources; record provenance. For new products or unavailable data, use clearly labeled synthetic fixtures or empty design targets. Do not present fixtures, estimates, simulated progress or invented results as measured facts. Protect sensitive data; share only necessary sanitized samples.

Map significant controls and behaviors to the target:
- **Existing:** supported in the current application or kit.
- **Composition:** realizable with existing primitives.
- **Extension:** feasible but needs component or application engineering; identify the gap, mechanism and validation needed.
- **Unverified:** feasibility is unresolved; investigate or qualify before calling the proposal ready.

A justified new component is allowed as a proposal. Browser-only behavior does not prove native support; do not silently add dependencies.

## 3. Explore directions and establish a design system

For genuine concept exploration, develop materially different hypotheses for the same user objective, each with its own plan, hierarchy, workflow, copy and trade-offs. For example, compare a persistent workspace, a guided flow and an activity-centered design. Vary navigation, priority, layout, density and interaction as appropriate; vary color and type when meaningful. Use the requested scope and number; otherwise favor a few useful concepts over many near-duplicates. Palette exploration is legitimate, but label it as such rather than distinct workflow design.

Reuse shared components and established facts deliberately. Within a single concept or product, keep the navigation shell, tokens, repeated controls and interaction patterns coherent. Different screens and states need task-appropriate content, not forced novelty. Establish accessible contrast, semantic status labels, typography, spacing, focus, motion and light/dark appearance where applicable. Use established project themes and tokens or propose changes explicitly.

Align neighboring inputs, selects, buttons and segmented controls to a shared height and baseline within each toolbar or form row. Include borders and padding in the measured outer height; prevent action labels and targets from shrinking beside flexible inputs. Define deliberate compact sizes for table actions, pagination or chips instead of shrinking arbitrary controls. Inspect actual rendered alignment at the smallest supported size.

For web forms and toolbars, check native controls in the target browsers. When Safari is in scope, include WebKit early. Compare `getBoundingClientRect()` heights and top edges of controls intended to align in the same row. Inspect the painted borders, text baselines and dropdown arrow at normal and enlarged zoom. Matching CSS values alone cannot establish alignment. If adjusting native appearance, preserve the select’s accessible name, visible arrow, focus ring and keyboard and pointer operation. Check forced colors where supported. Report Playwright WebKit separately from Safari on the target OS.

Establish visually and semantically distinct treatments for accents, errors, warnings, success, and informational states. Brand and accent colors may use any hue, provided they remain distinguishable from semantic statuses. Communicate status through meaningful icons and explicit labels rather than color alone.

Treat selection indicators according to the component's purpose. A linear navigation rail should have straight endpoints and must not curl with rounded container corners; separate the indicator or adjust local geometry. For selected content cards, rows and choices, prefer a coherent surface treatment and complete border when a navigation-style rail would be distracting. Preserve appropriate rounding elsewhere; review the actual rendered selected, hover and focus states rather than imposing one universal radius or selection style.

Recommend a direction with trade-offs; choose routine details within delegated authority and seek owner decisions only when retained or consequential. Preserve a previously selected direction unless a material choice is reopened.

When adding appearance alternatives, retain the approved original as an independently selectable, unchanged baseline and compare the effective tokens and rendered states before and after. Assign durable names and source/credit records to reusable palettes. Specify initial coloration and mode, explicit versus system-following behavior, persistence and fallback if storage is unavailable. Use current project theme contracts; do not silently change the default, remap shared semantics, or overwrite an approved palette when adding alternatives.

When alternatives are requested, inspect actual source or equivalent design structure and rendered results side by side. Compare tasks, hierarchy, navigation, section/control order, primary actions, flow, copy and relevant visual treatment. Identify shared patterns, superficial recolors and material differences. Count distinct structures when useful. Consolidate or revise redundant alternatives within scope. Shared code is not evidence of sameness; a clean render is not proof of differentiation.

## 4. Brief and construct the prototype

Use [the builder brief and review reference](references/brief-and-review.md) to specify the outcome, approved decisions, design hypothesis, product facts and fixtures, screen/state list, component mappings, required interactions, design system, exclusions, preserved originals, deliverables and observable checks.

Choose an artifact appropriate to the request: static concepts for early visual exploration, interactive HTML or another runnable prototype for workflow evaluation, or an authorized native design surface. Prefer inspectable, portable mockups for engineering handoff. Demonstrate relevant navigation, meaningful state transitions, validation, feedback, reset/restart, failure, partial/recovery and true success. Label simulated versus functional behavior. Do not perform real transactions, downloads, sharing or destructive operations merely to demonstrate a design. Preserve original references and isolate alternative candidates.

### Minimum presentation standard

For interactive workflow review, provide a complete review experience:

- **Openable artifact:** default to a standalone HTML file with embedded styles, scripts, interface assets and labeled fixtures that works offline without installation or a build step. Use another runnable surface when the user or target requires it; state its access requirements.
- **Connected flow:** make meaningful controls work from the task's natural entry to a visible outcome. Include relevant empty, loading, validation, interruption, failure, partial/recovery and completed states. Show what changed and what to do next. Keep operational controls reachable across relevant views and preserve selection, filters, drafts, scroll and pending review where the workflow requires them.
- **Review controls:** place scenario, viewport, appearance, alternative and reset controls outside the product viewport, clearly labeled as review tools. Offer only controls useful to this decision. Measure the app viewport independently of its surrounding presentation.
- **Comparable choices:** make requested alternatives directly selectable with concise trade-offs, a common task and comparable fixture/state. Preserve context when switching. When the owner delegates further design questions to visual options, demonstrate the consequential choices and continue routine refinement within that authority.
- **Feedback capture:** for decision-oriented studies, provide a choices panel with optional notes and a downloadable structured export. Identify the exact reviewed candidate separately from the feedback schema version. Include the selected alternative and relevant screen/state, appearance and measured app viewport context; keep any note-specific context attached to that note instead of inferring it from the screen open at export time. Verify exported identity and values against the delivered revision. Keep viewing an alternative, recording a tentative preference and approving a direction distinct. Preserve recorded choices locally with a session fallback when storage is unavailable; resetting the simulation must not silently erase them. Apply supplied preferences as clearly identified initial choices while keeping alternatives available until the owner settles them.
- **Coherent finish:** use aligned controls, readable paths and long names, useful density, accessible focus and keyboard operation, and the supported sizes/themes relevant to the product. Make the smallest supported layout usable before treating a larger render as ready.

Scale coverage to the requested slice. A static image request stays static; a small interaction study need not acquire unrelated screens, scenario controls or a feedback system. The baseline concerns a complete, truthful presentation of the agreed scope, not a larger product or extra approval stages.

Use an independent builder or reviewer when available and appropriate. Provide a self-contained brief and only relevant authorized context. Independently inspect the delivered candidate; if no independent reviewer is available, perform direct self-review and identify it as such.

## 5. Verify and refine

Report distinct evidence categories:
- **Data and product:** factual values, arithmetic, requirements, fixture labels, accurate copy and truthful completion states.
- **Structure:** task fit, coherence within a concept and differentiation between alternatives where requested.
- **Rendering:** personally inspect the actual candidate at the smallest supported size and a representative larger size, plus relevant themes and states; check hierarchy, legibility, contrast, control alignment, overflow, clipping, assets and affordances. Screenshots must be inspected, not merely captured.
- **Interaction:** exercise meaningful controls and transitions, including keyboard focus, reset, back, partial/failure, recovery and completed states where applicable. For comparative studies, check context preservation, choice/note persistence and the exported feedback.
- **Feasibility:** reconcile proposed behaviors with current target APIs and evidence; identify extension risks and unverified capabilities.
- **Visual craft:** selected companion and source/version/revision as available, applicable guidance and checks, adaptations and gaps.

For a failed check, record a finding with location/state, expected versus observed behavior, impact, evidence and an observable repair test. Use Focus Workflow for bounded difficult problems when available. Give specific corrections; after a failed repair, investigate the cause and change the approach rather than repeating the request. Preserve settled decisions, retest the finding and neighboring behavior, and verify the final candidate. Distinguish passed, failed and not-tested checks. A command succeeding, a screenshot existing or a builder reporting success is not sufficient evidence.

Use Next Workflow for sustained authorized execution and Reflection Workflow for evidence-backed improvements when useful; avoid duplicate process rituals.

## 6. Deliver and hand off

Provide the artifact and source locations, design brief, decision or compared concepts, component mappings, separate verification results, exclusions and remaining design or engineering gaps. Give actionable findings with evidence and acceptance checks for authorized implementation.

Lead the user handoff with the tested, downloadable artifact and an opened, verified preview link when an authorized preview route is available. Give a short path through the main flow and a compact comparison of the choices; explain how to return feedback. Keep detailed evidence in a linked companion or owning issue, identifying the exact candidate and distinguishing passed, failed and untested checks. Verify that the linked/downloaded artifact is the reviewed version. If preview access is unavailable, deliver the portable file and state that limit; do not require new public hosting to finish a private review.

When handing an approved design to implementers, link its exact revision and map each in-scope screen and meaningful state to the owning task. Alongside behavior, describe what a user must see, where and when. Include shared controls and existing areas that already look finished. Carry these checks into the parent completion criteria.

When reviewing implementation, compare the approved view side by side with the same state in the running build. Inspect the whole window, including unchanged regions. Record each material difference, its effect on the task, and the fix or authorized adaptation. Before closing a redesign parent, have an independent reviewer inspect the paired evidence across the integrated flow. Keep it open for missing comparisons or unresolved differences, even when every child passed its functional checks.

Use Acceptance Testing to qualify the actual built product on its required platforms. Prototype readiness does not establish native acceptance, grant implementation or release authority, or authorize changes to the real application.

## Attribution

The independent build/refine loop and structural comparison of alternatives draw on design practices contributed by Wren and shared by Peder. Impeccable is maintained by Paul Bakaus; Taste and imagegen-skills are maintained by Leonxlnx. Each companion retains its own license. This independently written workflow does not vendor those skills or import private product briefs or service-specific commands.

