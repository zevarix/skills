# Builder Brief, Concept Exploration, Appearance Contracts, and Interactive Prototypes

Load this reference when drafting a builder brief, exploring genuinely distinct concepts, defining additive appearance/theme contracts, or constructing an interactive prototype. Keep the brief proportional to the task, in an existing issue, design note, or portable companion to the mockup.

## Builder brief

| Field | Contents |
| --- | --- |
| Outcome | User, task, start state, successful end state, observable criteria |
| Context | Product, target framework and kit, authoritative references, constraints |
| Visual-craft guidance | Primary companion and task fit; source and available version/revision; relevant modes/checks, scoped complementary guidance, adaptations and limits |
| Hypothesis | What this concept changes, why, trade-offs |
| Preserved decisions | Product semantics, settled choices, original artifacts, exclusions |
| Data | Authorized sources, verified totals, fixtures and privacy labels |
| System | Tokens, typography, density, shared control heights/alignment, deliberate compact exceptions, semantic statuses, component-specific selection geometry, theme, accessibility |
| Appearance contract | Approved baseline identity, palette sources, initial default and mode, explicit/system behavior, persistence, fallback |
| Screens and transitions | Actual destination and state inventory; coverage/exclusions; navigation, controls, feedback, reset, partial/failure/recovery and true success |
| Implementation handoff | Approved revision and state, owning task, visible priority and placement, compact behavior, expected action and result |
| Feasibility | Existing / Composition / Extension / Unverified mapping |
| Presentation | Supported app viewports separate from review tools; relevant scenario/theme/reset controls; portable access and preview route |
| Owner choices | Alternatives and trade-offs, shared fixture/state, initial/tentative/approved decisions, local feedback and export where useful; exact candidate identity distinct from export schema version, with relevant review context |
| Deliverables | Exact candidate, tested downloadable artifact, verified preview when available, short review path, simulated versus functional behavior |
| Checks | Separate data, structure, rendering, interaction, feasibility and selected visual-craft checks |

For interactive comparisons, specify which context survives layout switches and which data belongs to the current view, operation, or session. Define what reset clears and retains. A supplied preference can seed the next revision without becoming final approval; preserve the user's wording and keep remaining choices reviewable.

## Genuine multi-concept exploration

Develop materially different hypotheses for the same user objective, each planned separately with its own hierarchy, workflow, copy, and trade-offs (for example, persistent workspace vs. guided flow vs. activity-centered design). Vary navigation, priority, layout, density, and interaction as appropriate; vary color and type when meaningful. Match requested scope and count, otherwise favor a few useful concepts over near-duplicates. Label palette exploration as palette exploration rather than distinct workflow design.

### Side-by-side structural comparison

Inspect actual source or equivalent design structure and rendered results side by side:
- Compare tasks, hierarchy, navigation, section/control order, primary actions, flow, copy, and visual treatment.
- Identify shared patterns, superficial recolors, and material differences; count distinct structures when useful.
- Consolidate or revise redundant alternatives within scope. Shared code or primitives are not evidence of sameness; a clean render is not proof of differentiation.

## Additive appearance and theme contracts

- Retain the approved original as an independently selectable, unchanged baseline and compare effective tokens and rendered states before and after.
- Assign durable names and source/credit records to reusable palettes.
- Specify initial coloration and mode, explicit versus system-following behavior, persistence, and storage-unavailable fallback.
- Follow current project theme contracts; never silently change the default, remap shared semantics, or overwrite an approved palette.

## Artifact selection and safe demonstration

Choose an artifact proportional to the request: static concepts for early visual exploration, interactive HTML or another runnable prototype for workflow evaluation, or an authorized native design surface. Prefer inspectable, portable mockups for engineering handoff. Demonstrate navigation, meaningful state transitions, validation, feedback, reset/restart, failure, partial/recovery, and true success. Label simulated versus functional behavior; never perform real transactions, downloads, sharing, or destructive operations merely to demonstrate a design. Preserve original references and isolate alternative candidates.

## Minimum presentation standard for interactive prototypes

For interactive workflow review, deliver a complete review experience:

- **Openable artifact:** Default to a standalone HTML file with embedded styles, scripts, interface assets, and labeled fixtures working offline without installation or a build step. Use another runnable surface when required and state its access requirements.
- **Connected flow:** Make meaningful controls work from natural entry to a visible outcome. Include relevant empty, loading, validation, interruption, failure, partial/recovery, and completed states; show what changed and what to do next. Keep operational controls reachable across views and preserve selection, filters, drafts, scroll, and pending review where needed.
- **Review controls:** Place scenario, viewport, appearance, alternative, and reset controls outside the product viewport, clearly labeled as review tools. Offer only controls useful to this decision, and measure the app viewport independently of surrounding review chrome.
- **Comparable choices:** Make requested alternatives directly selectable with concise trade-offs, a common task, and comparable fixture/state, preserving context when switching. When the owner delegates further questions to visual options, demonstrate consequential choices and continue routine refinement within that authority.
- **Feedback capture:** For decision-oriented studies, provide a choices panel with optional notes and a downloadable structured export:
  - Identify the exact reviewed candidate separately from the feedback schema version.
  - Record selected alternative plus relevant screen/state, appearance, and measured app viewport context; attach note-specific context directly to each note instead of inferring it from the screen open at export time.
  - Verify exported identity and values against the delivered revision.
  - Keep viewing an alternative, recording a tentative preference, and approving a direction distinct.
  - Persist recorded choices locally with a session fallback when storage is unavailable; resetting the simulation must not silently erase recorded choices.
  - Seed supplied preferences as clearly identified initial choices while keeping alternatives selectable until the owner settles them.
- **Coherent finish:** Deliver aligned controls, readable paths and long names, useful density, accessible focus and keyboard operation, and relevant sizes/themes. Make the smallest supported layout usable before treating a larger render as ready.

## Scope scaling and independent review

Scale coverage to the requested slice: static requests stay static, and small interaction studies need no unrelated screens, scenario controls, or feedback panels. The baseline means truthful coverage of agreed scope, not a larger product or extra approval stages.

Use an independent builder or reviewer when available and appropriate with a self-contained brief and authorized context. Independently inspect the delivered candidate; when no independent reviewer is available, perform direct self-review and label it as such.
