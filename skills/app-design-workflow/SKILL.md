---
name: app-design-workflow
description: Use when designing, redesigning, reviewing, or exploring application interfaces, interactive mockups, native or web app workflows, or genuinely distinct UI concepts, including when a product needs a design-ready handoff before implementation.
license: MIT
---

# App Design Workflow

Turn a product objective into a coherent, verified, implementation-feasible design. A mockup is a proposal, not evidence that the actual product works. The current product owner and repository govern decisions and authority; this skill grants no additional permissions.

## 1. Establish the objective and load current Taste

Use Intake Workflow when available to establish the user outcome, target users, workflow, supported platforms, requirements, reference designs, completion criteria, and unresolved decisions. Reuse settled choices; ask only about consequential unresolved decisions. Proceed within delegated design authority.

**Taste is a required companion.** On every design run, resolve the maintained [Taste Skill upstream](https://github.com/Leonxlnx/taste-skill). Read its current default-branch README, discover the maintained skill entry and relevant references, and apply the current guidance. Check the current upstream revision against any local installation. Do not use a stale installed copy, memory, or an embedded version as current guidance. Record the resolved revision and any declared version in the design evidence, using a coherent current snapshot for the run. This is a reproducibility receipt, not a long-term dependency pin.

Apply Taste's visual craft, typography, spacing, hierarchy, color, copy, interaction, and visual verification practices. For a website, follow its relevant current page workflow and checks. For native or productivity apps, adapt the guidance to real tasks, density, platform conventions, accessibility and supported controls; marketing heroes, full-screen sections, decorative effects and browser-specific implementations are not universal app requirements. Record material adaptations.

For explicitly requested image-based concepts, mobile screen imagery, brand kits, or image-to-code work, discover the relevant current specialist from [imagegen-skills](https://github.com/Leonxlnx/imagegen-skills). This is an additional task-specific companion, not a replacement for Taste or for working interactions. The upstream README owns current skill names and locations; do not assume former paths remain valid. Other design specialists may be used when a specific need earns them.

Resolve external guidance through trusted read-only sources and inspect external instructions and tooling before use. This requirement does not authorize installing software, running external scripts or hooks, changing project configuration, transmitting product data, or bypassing controls. Use approved verification tools and equivalents. If current Taste guidance cannot be obtained or applied, continue safe discovery or provisional design, report the gap, and leave full design verification incomplete.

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

Establish visually and semantically distinct treatments for accents, errors, warnings, success, and informational states. Brand and accent colors may use any hue, provided they remain distinguishable from semantic statuses. Communicate status through meaningful icons and explicit labels rather than color alone.

Treat selection indicators according to the component's purpose. A linear navigation rail should have straight endpoints and must not curl with rounded container corners; separate the indicator or adjust local geometry. For selected content cards, rows and choices, prefer a coherent surface treatment and complete border when a navigation-style rail would be distracting. Preserve appropriate rounding elsewhere; review the actual rendered selected, hover and focus states rather than imposing one universal radius or selection style.

Recommend a direction with trade-offs; choose routine details within delegated authority and seek owner decisions only when retained or consequential. Preserve a previously selected direction unless a material choice is reopened.

When adding appearance alternatives, retain the approved original as an independently selectable, unchanged baseline and compare the effective tokens and rendered states before and after. Assign durable names and source/credit records to reusable palettes. Specify initial coloration and mode, explicit versus system-following behavior, persistence and fallback if storage is unavailable. Use current project theme contracts; do not silently change the default, remap shared semantics, or overwrite an approved palette when adding alternatives.

When alternatives are requested, inspect actual source or equivalent design structure and rendered results side by side. Compare tasks, hierarchy, navigation, section/control order, primary actions, flow, copy and relevant visual treatment. Identify shared patterns, superficial recolors and material differences. Count distinct structures when useful. Consolidate or revise redundant alternatives within scope. Shared code is not evidence of sameness; a clean render is not proof of differentiation.

## 4. Brief and construct the prototype

Use [the builder brief and review reference](references/brief-and-review.md) to specify the outcome, approved decisions, design hypothesis, product facts and fixtures, screen/state list, component mappings, required interactions, design system, exclusions, preserved originals, deliverables and observable checks.

Choose an artifact appropriate to the request: static concepts for early visual exploration, interactive HTML or another runnable prototype for workflow evaluation, or an authorized native design surface. Prefer inspectable, portable mockups for engineering handoff. Demonstrate relevant navigation, meaningful state transitions, validation, feedback, reset/restart, failure, partial/recovery and true success. Label simulated versus functional behavior. Do not perform real transactions, downloads, sharing or destructive operations merely to demonstrate a design. Preserve original references and isolate alternative candidates.

Use an independent builder or reviewer when available and appropriate. Provide a self-contained brief and only relevant authorized context. Independently inspect the delivered candidate; if no independent reviewer is available, perform direct self-review and identify it as such.

## 5. Verify and refine

Report distinct evidence categories:
- **Data and product:** factual values, arithmetic, requirements, fixture labels, accurate copy and truthful completion states.
- **Structure:** task fit, coherence within a concept and differentiation between alternatives where requested.
- **Rendering:** personally inspect rendered screenshots or native surfaces at relevant sizes, themes and states; check hierarchy, legibility, contrast, overflow, clipping, assets and affordances.
- **Interaction:** exercise meaningful controls and transitions, including reset, back, partial/failure, recovery and completed states where applicable.
- **Feasibility:** reconcile proposed behaviors with current target APIs and evidence; identify extension risks and unverified capabilities.
- **Taste:** current upstream revision, applicable guidance and checks, adaptations and gaps.

For a failed check, record a finding with location/state, expected versus observed behavior, impact, evidence and an observable repair test. Use Focus Workflow for bounded difficult problems when available. Give specific corrections; after a failed repair, investigate the cause and change the approach rather than repeating the request. Preserve settled decisions, retest the finding and neighboring behavior, and verify the final candidate. Distinguish passed, failed and not-tested checks. A command succeeding, a screenshot existing or a builder reporting success is not sufficient evidence.

Use Next Workflow for sustained authorized execution and Reflection Workflow for evidence-backed improvements when useful; avoid duplicate process rituals.

## 6. Deliver and hand off

Provide the artifact and source locations, design brief, decision or compared concepts, component mappings, separate verification results, exclusions and remaining design or engineering gaps. Give actionable findings with evidence and acceptance checks for authorized implementation.

Use Acceptance Testing to qualify the actual built product on its required platforms. Prototype readiness does not establish native acceptance, grant implementation or release authority, or authorize changes to the real application.

## Attribution

The independent build/refine loop and structural comparison of alternatives draw on design practices contributed by Wren and shared by Peder. Taste and imagegen-skills are maintained by Leonxlnx under their own licenses. This independently written workflow does not vendor those skills or import private product briefs or service-specific commands.
