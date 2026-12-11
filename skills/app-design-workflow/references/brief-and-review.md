# Builder brief and review

Keep the brief proportional to the task, in an existing issue, design note, or portable companion to the mockup.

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

For alternatives, plan each separately and compare the finished structures; shared primitives are not evidence of sameness. For screens within a single concept, favor consistency and task-appropriate states.

For an interactive comparison, specify which context survives layout switches and which data belongs to the current view, operation or session. Define what reset clears and what it retains. A supplied preference can seed the next revision without becoming final approval; preserve the user's wording and keep the remaining choices reviewable.

## Broad study navigation and handoff

For a broad study, add a searchable review index or direct links when they reduce review effort. Distinguish shortcuts that prepare sample state from product navigation that must honor prerequisites. Opening a prepared scenario does not show that the ordinary product flow can reach it. Exercise natural entry separately, including unavailable destinations and their explanations when relevant.

Map meaningful detail views, retained reviews, dialogs and pickers as well as their enclosing workspaces. Reaching a parent form does not establish the intended leaf destination, focus or return behavior. Use a compact table when it clarifies a broad redesign; a small study can record the same facts in prose.

| Prototype destination/state | Product destination or owner | Classification | Prerequisite | Entry and return behavior | Disposition |
| --- | --- | --- | --- | --- | --- |
| Exact reference ID | Current route, component or workflow | Product destination, state of another destination, or simulated-only fixture | Source, selection or saved work needed | Intended focus and preserved return context | Retained, proposed, deferred or excluded; implementation/native evidence recorded separately |

Keep prototype coverage and implementation status separate while implementation is in progress. A directory count may include sample states and is not a count of accepted product routes. Choose relevant state, viewport and theme combinations; distinguish structural checks, personally inspected renders and exercised transitions instead of treating a large matrix as proof of usability.

## Refinement record

Record each material finding:
- Stable identifier, severity or user impact, exact candidate and screen/state/control.
- Expected versus observed result, with directly inspectable evidence.
- Proposed correction, confirmed cause versus hypothesis, and why it fits the product.
- Observable retest and neighboring behavior to protect.
- Final result: passed, failed, or not tested, with candidate identity and reason for any gap.

If repair fails, reproduce the problem and change the correction after diagnosing its cause. For example, an action bar obscuring a table row is not fixed by changing its color. Determine whether an overlay or layout constraint is responsible; then check that the last row is readable and reachable at relevant sizes.

## Delivery

Record candidate location and identity, design decision or recommendation, coverage and exclusions, and separate data, structure, render, interaction, feasibility and selected visual-craft results. Attach evidence and actionable findings. Distinguish mockup-ready, provisional and native-acceptance-incomplete states.

Present the working preview and downloadable artifact first, then a concise comparison and a few steps through the demo. For a decision study, point to its choices/notes/export controls. Identify verified sizes, modes and meaningful interactions without implying an exhaustive matrix. Preserve the exact tested artifact when a later revision is published, and verify that every delivered link/file points to the intended revision. A blocked preview route does not invalidate a tested offline artifact; report the limitation accurately.

## Proposed behavioral evaluation cases

These are evaluation scenarios, not evidence of executed agent tests. Use isolated representative tasks with and without the skill; compare actual outputs and rendered artifacts.

| Scenario | Expected behavior |
| --- | --- |
| Three concepts are one recolored layout | Identify sameness; revise or label palette exploration |
| Related screens within one app | Preserve coherent shell, controls and tokens |
| Short buttons beside taller search fields | Match outer heights and alignment within the row; preserve deliberate compact table actions and prevent flex shrink |
| A toolbar select looks half as tall as adjacent buttons in Safari despite shared CSS | Measure the controls themselves and inspect their painted edges. Recheck the longest option at enlarged zoom, open the picker and change the selection. Keep Safari verification open if only Playwright WebKit ran. |
| Owner requests visual options for further questions | Demonstrate consequential alternatives using comparable fixture/state; continue within delegated authority |
| Owner returns tentative exported choices | Seed the next review with those preferences, retain alternatives and distinguish the feedback from final approval |
| Feedback returned after a newer mockup revision | Identify the exact reviewed candidate separately from schema version; retain relevant variant, screen/state, appearance and app viewport context, including context attached to individual notes |
| Reset after selecting alternatives and adding a note | Reset demo state according to its contract; retain review feedback and confirm export/persistence behavior |
| Workflow proposal has polished but inert controls | Make the natural-entry main flow reach a visible outcome; exercise relevant alternate states and keyboard navigation |
| Compact app preview inside a review toolbar | Measure the product viewport separately and inspect its smallest supported size; do not count the surrounding toolbar as app space |
| Preview link differs from the reviewed download | Verify artifact identity and correct the handoff before claiming readiness |
| Existing seven-view app, three proposed concepts | Inventory real destinations and detail states; map coverage without replacing behavior |
| Review directory opens a prepared recovery scenario | Keep review access separate from product prerequisites; exercise the ordinary entry path before claiming reachability |
| Parent workspace opens but its saved review has no direct route | Map the saved review as a meaningful leaf destination; record its entry, focus and return behavior without counting parent access as completion |
| Curved inset highlight copied from navigation into cards | Keep linear navigation indicators straight; use an appropriate full border/surface on content selections, retain suitable rounding elsewhere |
| Add palettes to an accepted mockup | Preserve the original effective palette/default and compare before/after rendering; alternatives are additive |
| Explicit appearance selection after reload or system change | Follow the documented appearance contract, persist selection and handle storage failure without modifying product state |
| Red brand accent and color-only status indicators | Preserve the brand hue when useful; distinguish accent and semantic treatments, and use meaningful icons and explicit labels rather than color alone |
| Native modal support unknown | Map composition, extension or unverified capability; no browser-only proof |
| New app without telemetry | Label fixtures or empty target; no false measured data |
| Existing dataset with inconsistent totals | Verify source and correct or flag before verdict |
| Partial completion with held items | Show partial and true success separately |
| Sticky footer still hides last row after repair | Diagnose, change repair, retest relevant sizes |
| Light and dark mode | Inspect both rendered modes and meaningful states |
| Dense existing native or productivity app | Default to Impeccable; select applicable guidance and preserve product density, tokens, accessibility and platform controls |
| Company website redesign | Consider Taste for the website task; do not exclude it merely because the site already exists |
| Explicit companion choice differs from the default | Honor the user/project choice and adapt it to target requirements |
| Vetted installed snapshot available, upstream offline | Use the snapshot and record its source/version/revision; no mandatory refresh or unverified latest claim |
| Selected companion unavailable or material version/API uncertainty | Resolve an authorized suitable source or alternative; otherwise report affected checks as incomplete and continue safe provisional work |
| Companion proposes context files or output directories | Reuse existing context and approved locations; no automatic creation, overwrite or commit of `PRODUCT.md`, `DESIGN.md` or `.impeccable/` |
| A specific gap benefits from another companion | Use scoped complementary guidance and reconcile conflicts; do not load overlapping full packs by default |
| Image-based mobile concept requested | Resolve appropriate current imagegen specialist; no claim of working UI from images |
| Delegated design decisions | Proceed within authority, ask only retained material choices |
| Stop works from the footer but the approved running view places it beside progress | Credit safe stopping separately. Compare both running views, record whether Stop remains discoverable while scrolling and resolve the placement before accepting the design. |
| Mockup-only request | Deliver prototype evidence; no actual product mutation or native-acceptance claim |

