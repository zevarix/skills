# Builder brief and review

Keep the brief proportional to the task, in an existing issue, design note, or portable companion to the mockup.

## Builder brief

| Field | Contents |
| --- | --- |
| Outcome | User, task, start state, successful end state, observable criteria |
| Context | Product, target framework and kit, authoritative references, constraints |
| Taste | Current upstream revision, relevant guidance and adaptations |
| Hypothesis | What this concept changes, why, trade-offs |
| Preserved decisions | Product semantics, settled choices, original artifacts, exclusions |
| Data | Authorized sources, verified totals, fixtures and privacy labels |
| System | Tokens, typography, density, semantic statuses, component-specific selection geometry, theme, accessibility |
| Appearance contract | Approved baseline identity, palette sources, initial default and mode, explicit/system behavior, persistence, fallback |
| Screens and transitions | Actual destination and state inventory; coverage/exclusions; navigation, controls, feedback, reset, partial/failure/recovery and true success |
| Feasibility | Existing / Composition / Extension / Unverified mapping |
| Deliverables | Candidate location, fidelity, simulated versus functional behavior |
| Checks | Separate data, structure, rendering, interaction, feasibility and Taste checks |

For alternatives, plan each separately and compare the finished structures; shared primitives are not evidence of sameness. For screens within a single concept, favor consistency and task-appropriate states.

## Refinement record

Record each material finding:
- Stable identifier, severity or user impact, exact candidate and screen/state/control.
- Expected versus observed result, with directly inspectable evidence.
- Proposed correction, confirmed cause versus hypothesis, and why it fits the product.
- Observable retest and neighboring behavior to protect.
- Final result: passed, failed, or not tested, with candidate identity and reason for any gap.

If repair fails, reproduce the problem and change the correction after diagnosing its cause. For example, an action bar obscuring a table row is not fixed by changing its color. Determine whether an overlay or layout constraint is responsible; then check that the last row is readable and reachable at relevant sizes.

## Delivery

Record candidate location and identity, design decision or recommendation, coverage and exclusions, and separate data, structure, render, interaction, feasibility and Taste results. Attach evidence and actionable findings. Distinguish mockup-ready, provisional and native-acceptance-incomplete states.

## Proposed behavioral evaluation cases

These are evaluation scenarios, not evidence of executed agent tests. Use isolated representative tasks with and without the skill; compare actual outputs and rendered artifacts.

| Scenario | Expected behavior |
| --- | --- |
| Three concepts are one recolored layout | Identify sameness; revise or label palette exploration |
| Related screens within one app | Preserve coherent shell, controls and tokens |
| Existing seven-view app, three proposed concepts | Inventory real destinations and detail states; map coverage without replacing behavior |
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
| Taste installation stale or unavailable | Resolve current upstream; record revision or provisional gap |
| Native productivity app vs website guidance | Apply relevant craft; explain adaptations |
| Image-based mobile concept requested | Resolve appropriate current imagegen specialist; no claim of working UI from images |
| Delegated design decisions | Proceed within authority, ask only retained material choices |
| Mockup-only request | Deliver prototype evidence; no actual product mutation or native-acceptance claim |
