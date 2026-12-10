# Documentation and diagrams

Use the reader's task to decide what to explain and how to present it. Keep a
small request small; a diagram does not require a lesson plan or a new toolchain.

## Contents

- [Ground the explanation](#ground-the-explanation)
- [Check a UI walkthrough](#check-a-ui-walkthrough)
- [Establish diagram meaning before layout](#establish-diagram-meaning-before-layout)
- [Choose the authoring format](#choose-the-authoring-format)
- [Check the delivered result](#check-the-delivered-result)
- [Preserve a maintainable deliverable](#preserve-a-maintainable-deliverable)

## Ground the explanation

Establish who will read the material, what they should understand or do afterward,
and where it will be read. Reuse the supplied brief and project conventions.
Ask only when a missing detail would materially change the result.

Inspect current source, configuration, UI, and existing documentation relevant
to the claims. Trace actual inputs, outputs, state, and system boundaries before
describing an application. Distinguish observed behavior, source-derived behavior,
proposals, and illustrative examples. Cite the owning files or primary sources at
a useful level; record a revision or version when it affects reproducibility.
If access is missing, explain the supported portion and label the gaps. Do not
invent integrations, commands, screens, or behavior to complete a polished story.

Choose a structure that serves the request:

| Reader's need | Useful content |
| --- | --- |
| Complete a task | Relevant prerequisites, ordered actions, expected result, and recovery from a likely failure. |
| Understand a system | Purpose, major responsibilities, boundaries, and one representative flow with its important alternative or failure path. |
| Look up a detail | Exact names, inputs, outputs, defaults, constraints, and a small example where helpful. |
| Diagnose a problem | Observable symptom, checks that distinguish causes, and evidence-backed remedies. |

Use consistent names from the product or source. Introduce unfamiliar terms when
needed. Keep the main path easy to follow and put optional detail after it.
Use current screenshots for UI explanations when useful; do not present invented
screens as the application's actual interface.

## Check a UI walkthrough

1. Identify the build and audience the guide covers. Start where the reader
   starts. Follow the rendered steps in order with safe examples, including a
   likely recovery path. Check exact labels, prerequisites, visible results and
   what changes or persists. For example, after clearing filters, check whether
   a selected folder still limits the list and show how to restore all items.
2. Compare the step and its illustration with the matching full application
   window. Include the approved design for a redesign review. Teach the observed
   route. Record unresolved product differences separately. Check other pages
   using the same image or control, even when an older route still works.
3. Retain accurate images. Replace misleading ones with privacy-safe captures or
   remove them until available. Record provenance and any crop or redaction.
   Check captions, alternative text, full-size links and legibility in the
   rendered guide at intended widths. Make each step usable without the image.
4. Distinguish application walkthroughs from page rendering checks. Name the
   versions and platforms actually exercised and flag missing comparisons.

## Establish diagram meaning before layout

State the question the visual answers, then identify the necessary entities,
relationships, sequence, or states. Pick the diagram type from that question.
Keep a visual focused on one concern and split distinct views when needed.

Label what arrows mean: data transfer, control flow, dependency, or sequence.
Make direction and branching unambiguous. Distinguish required steps from optional
support, feedback, and alternatives; proximity or an unlabeled arrow must not
invent a dependency. Keep proposals and hypothetical examples visibly distinct
from verified architecture. Use a legend only when the notation needs one.

A plain paragraph, table, or code example may be clearer. Do not add a diagram
solely because a renderer is available.

## Choose the authoring format

Follow explicit user choices and the destination's supported formats first.
Prefer existing project conventions. For a maintained technical diagram with no
established format, start with D2 when available and suitable.

| Format | Choose it for | Maintenance or delivery consideration |
| --- | --- | --- |
| [D2](https://www.d2lang.com/tour/intro/) | Diagrams that evolve with a repository and benefit from declarative source and automatic layout. | Retain the `.d2` source and rendering configuration, including the layout engine. Inspect the exported result in its destination. |
| [Mermaid](https://mermaid.js.org/intro/) | Compact diagrams embedded in supported Markdown, including flow, sequence, and state explanations. | Retain the text source and check the host's supported syntax and version. |
| [Handwritten SVG](https://www.w3.org/TR/SVG2/intro.html) | Small, precise illustrations with custom composition, symbols, or annotations. | Treat the authored SVG as source; account for manual placement and connector maintenance as it grows. |
| [Archify](https://github.com/tt-a1i/archify) | Explorable architecture documentation where supporting detail and interaction help the reader. | Preserve the typed JSON source with the standalone HTML. For a static destination, export and check a view that communicates the essential meaning without interaction. |
| Image generation | Conceptual illustrations or visual metaphors where exact technical structure is unnecessary. | Use programmatic diagrams for exact topology, labels, steps, and quantitative information. |

For quantitative comparisons, use a table or a plotting tool driven by the data.
For UI tasks, use observed screenshots or a requested mockup, clearly identified.

These are options, not required installations. Inspect available capabilities and
current official documentation before relying on a renderer or command. If the
preferred tool is unavailable, use a suitable supported alternative and explain
any material tradeoff; respect existing installation and execution authority.
Do not silently change an explicitly requested format. Consult version-specific
help for Archify finalization and export rather than assuming every export route
has the same dependencies or preserves the interactive experience.

## Check the delivered result

1. **Meaning:** compare claims, labels, connections, branches, and boundaries with
   the evidence. Confirm the text and diagram tell the same story.
2. **Rendering:** render and visually inspect the final output at its intended
   reading size and in its target embedding when possible. Check label clipping,
   connector crossings, spacing, contrast, and font fallback. Check narrow widths
   and light/dark backgrounds when those are delivery requirements.
3. **Use:** verify documented commands or actions within existing authorization
   when practical. For interactive documentation, exercise relevant navigation,
   keyboard access, and controls; verify the static export separately. Keep
   essential meaning accessible in accompanying text, without color or hover alone.
4. **Evidence:** distinguish source review, parsing or renderer checks, visual
   inspection, and actions actually exercised. Report unavailable checks and their
   practical limits. A successful export is not proof of readability or behavior.

Scale checks to the deliverable. A brief inline diagram needs a focused check,
not a product-wide test campaign. Use the relevant design, browser, or acceptance
workflow only when its domain is materially involved; documentation does not
grant implementation, publication, or deployment authority.

## Preserve a maintainable deliverable

Keep editable source with the owning documentation. For generated exports, retain
the regeneration command and relevant tool version, layout, theme, or font choices
where needed. Make lasting corrections in the source; avoid hand-editing generated
output that the next render will overwrite. Handwritten SVG is itself source.

Deliver the requested explanation or artifact, a short text equivalent for the
visual, and any meaningful evidence gaps. Keep project-specific architecture and
private material in their authorized project, not in this reusable skill.
