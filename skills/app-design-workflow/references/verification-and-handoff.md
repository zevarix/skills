# Verification, Destination Mapping, Concept-vs-Build Review, and Handoff

Load this reference when running full visual/accessibility/WebKit verification, logging a Refinement Record, mapping broad redesign destinations, reviewing an implemented build against an approved concept, or preparing user review and engineering handoffs.

## Detailed verification checks

Report separate, non-conflated evidence across all six categories:

- **Data and product:** Factual values, arithmetic, requirements, fixture labels, accurate copy, and truthful completion states.
- **Structure:** Task fit, intra-concept coherence, and inter-alternative differentiation where requested.
- **Rendering & cross-browser accessibility:** Personally inspect the candidate at the smallest supported size and a representative larger size, across light/dark themes and states; check hierarchy, legibility, contrast, overflow, clipping, assets, affordances, focus rings, and forced colors where supported. For web forms and toolbars (including WebKit early when Safari is in scope), compare `getBoundingClientRect()` heights and top edges (CSS equality alone cannot prove alignment), inspect painted borders, text baselines, and dropdown arrows at normal and enlarged zoom with the longest realistic option text, open native pickers to verify selection changes, preserve accessible name/arrow/focus/keyboard/pointer behavior when styling native controls, and keep target-OS Safari verification open if only Playwright WebKit ran.
- **Interaction:** Exercise meaningful controls and transitions, including keyboard-only navigation, focus order, reset, back, partial/failure, recovery, and completed states; for comparative studies, verify context preservation, choice/note persistence, and exported feedback.
- **Feasibility:** Reconcile proposed behaviors with target APIs and evidence; identify extension risks and unverified capabilities.
- **Visual craft:** Selected companion, source and available version/revision, applicable guidance and checks, material adaptations, and gaps.

## Refinement record and root-cause repair

Record each material finding with:
- Stable identifier, severity or user impact, exact candidate, and screen/state/control.
- Expected versus observed result with directly inspectable evidence.
- Proposed correction, confirmed cause versus hypothesis, and why it fits the product.
- Observable retest and neighboring behavior to protect.
- Final result: passed, failed, or not tested, with candidate identity and reason for any gap.

Use Focus Workflow for bounded difficult problems when available. Give specific corrections; if repair fails, reproduce the problem, diagnose the underlying cause, and change the approach rather than repeating the request (for example, an action bar obscuring a table row is not fixed by recoloring it — determine whether an overlay or layout constraint causes it, then confirm the last row is readable and reachable at relevant sizes). Preserve settled decisions, retest both the finding and neighboring behavior, and verify the final candidate. Use Next and Reflection workflows when useful without duplicate process rituals.

## Broad study navigation and destination mapping

For a broad study, add a searchable review index or direct links when they reduce review effort. Distinguish shortcuts that prepare sample state from product navigation that must honor prerequisites; opening a prepared scenario does not show that the ordinary product flow can reach it, so exercise natural entry separately, including unavailable destinations and explanations.

Map meaningful detail views, retained reviews, dialogs, and pickers as well as enclosing workspaces. Reaching a parent form does not establish the intended leaf destination, focus, or return behavior. Use a compact table for broad redesigns (a small study can record the same facts in prose):

| Prototype destination/state | Product destination or owner | Classification | Prerequisite | Entry and return behavior | Disposition |
| --- | --- | --- | --- | --- | --- |
| Exact reference ID | Current route, component, or workflow | Product destination, state of another destination, or simulated-only fixture | Source, selection, or saved work needed | Intended focus and preserved return context | Retained, proposed, deferred, or excluded; implementation/native evidence recorded separately |

Keep prototype coverage and implementation status separate while implementation is in progress; a directory count may include sample states and is not a count of accepted product routes. Choose relevant state, viewport, and theme combinations, distinguishing structural checks, personally inspected renders, and exercised transitions rather than treating a large matrix as proof of usability.

## User review handoff

Record candidate location/identity, design brief, decision or recommendation, coverage and exclusions, component mappings, separate six-category verification results, and remaining design or engineering gaps with actionable findings and acceptance checks. Distinguish mockup-ready, provisional, and native-acceptance-incomplete states.

- Lead with the tested, downloadable artifact and an opened, verified preview link when an authorized preview route exists.
- Give a short path through the main flow, a compact comparison of choices, and clear feedback instructions (pointing to choices/notes/export controls for decision studies).
- Keep detailed evidence in a linked companion or owning issue, identifying verified sizes, modes, and meaningful interactions without implying an exhaustive matrix, and distinguishing passed, failed, and untested checks.
- Preserve the exact tested artifact when publishing a later revision, and verify every linked/downloaded file matches the reviewed revision.
- If preview access is unavailable or blocked, deliver the tested portable offline artifact and state the limitation; never require new public hosting for a private review.

## Design-to-engineering handoff

- Link the exact approved revision (distinct from feedback schema versions) and map each in-scope screen, meaningful state, shared control, already-finished area, and leaf destination to its owning task.
- Alongside behavior, describe what a user must see, where, and when — including visible priority, placement, compact behavior, prerequisites, entry/focus/return behavior, appearance contract (unchanged baseline, additive palette names/credit, initial default/mode, explicit vs. system behavior, persistence, storage fallback, and never remapping shared semantics), and component feasibility gaps.
- Carry these visual and behavioral checks into the parent completion criteria.

## Concept-vs-implementation review and acceptance boundary

- Compare the approved view side by side with the same state in the running build, inspecting the whole window including unchanged regions and shared controls.
- Record each material difference (separating behavior from visual placement — e.g., crediting safe stopping separately while resolving a misplaced Stop button while scrolling), its effect on the task, and the fix or authorized adaptation.
- Before closing a redesign parent, have an independent reviewer inspect paired evidence across the integrated flow; keep the parent open for missing comparisons or unresolved differences even when every child passed its functional checks.
- Use Acceptance Testing to qualify the actual built product on its required platforms. Prototype readiness never establishes native acceptance or grants implementation or release authority.
