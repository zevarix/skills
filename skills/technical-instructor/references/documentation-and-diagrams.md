# Documentation and diagrams

Let the reader's task determine scope and format. Keep small requests small—a diagram needs no lesson plan or new toolchain.

## Ground the explanation

Establish audience, intended outcome, and destination from the supplied brief and project conventions; ask only when a missing detail would materially change the result.

Inspect current source, configuration, UI, and existing docs relevant to every claim. Trace actual inputs, outputs, state, and system boundaries before describing a system. Distinguish observed behavior, source-derived behavior, proposals, and illustrative examples. Cite owning files or primary sources and record revision/version when reproducibility depends on it. If access is missing, explain the supported part and label gaps—never invent integrations, commands, screens, or behavior.

| Reader's need | Useful content |
| --- | --- |
| Complete a task | Prerequisites, ordered actions, expected result, and recovery from a likely failure. |
| Understand a system | Purpose, major responsibilities, boundaries, and one representative flow with key alternatives or failures. |
| Look up a detail | Exact names, inputs, outputs, defaults, constraints, and a small example where helpful. |
| Diagnose a problem | Observable symptom, distinguishing checks, and evidence-backed remedies. |

Use consistent product/source names, introduce unfamiliar terms when needed, and put the main path before optional detail. Use observed screenshots for UI explanations when helpful; never present invented screens as the actual interface.

## Check a UI walkthrough

1. Identify the covered build and audience. Start where the reader starts, following rendered steps in order with safe examples and a likely recovery path. Verify exact labels, prerequisites, visible results, and what changes or persists (e.g., whether a selected folder still filters the list after clearing filters, and how to restore all items).
2. Compare each step and illustration against the matching full application window (plus approved design for redesign reviews). Teach the observed route, record unresolved product differences separately, and check other pages sharing the same image or control even when an older route still works.
3. Retain accurate images; replace misleading ones with privacy-safe captures or remove until available. Record provenance, crops, and redactions. Verify captions, alt text, full-size links, and legibility at intended widths; ensure every step works without the image.
4. Distinguish application walkthroughs from page rendering checks. Name exercised versions and platforms, and flag missing comparisons.

## Establish diagram meaning before layout

State the question the visual answers, identify required entities, relationships, sequence, or states, and choose the diagram type from that question. Focus each visual on one concern; split distinct views when needed.

Label arrow semantics (data transfer, control flow, dependency, sequence) with unambiguous direction and branching. Distinguish required steps from optional support, feedback, and alternatives so proximity or unlabeled arrows never imply false dependencies. Keep proposals and hypotheticals visibly distinct from verified architecture. Add a legend only when notation needs one. Prefer prose, a table, or a code example when clearer; never add a diagram solely because a renderer is available.

## Choose the authoring format

Honor explicit user choices and host support first, then project conventions. For maintained technical diagrams without an established format, prefer D2 when available and suitable.

| Format | Best for | Maintenance & delivery notes |
| --- | --- | --- |
| [D2](https://www.d2lang.com/tour/intro/) | Evolving repo diagrams benefiting from declarative source and automatic layout. | Keep `.d2` source and rendering config (including layout engine); inspect export in destination. |
| [Mermaid](https://mermaid.js.org/intro/) | Compact flow, sequence, and state diagrams embedded in supported Markdown. | Keep text source and verify host syntax/version support. |
| [Handwritten SVG](https://www.w3.org/TR/SVG2/intro.html) | Small, precise illustrations with custom composition, symbols, or annotations. | Treat SVG as source; weigh manual placement and connector upkeep as it grows. |
| [Archify](https://github.com/tt-a1i/archify) | Explorable architecture docs where interaction and supporting detail help readers. | Keep typed JSON source with standalone HTML; for static hosts, export and verify a self-sufficient static view. |
| Image generation | Conceptual illustrations or visual metaphors without exact technical structure. | Use programmatic diagrams for exact topology, labels, steps, and quantitative data. |

Use tables or data-driven plots for quantitative comparisons, and observed screenshots or clearly labeled mockups for UI tasks.

These formats are options, not required installs. Check available tools and current official docs before relying on a renderer or command; if preferred tooling is unavailable, use a supported alternative, explain material tradeoffs, and respect install/execution authority. Never silently change an explicitly requested format. Check version-specific Archify help for finalization and export rather than assuming uniform dependencies or interactive fidelity.

## Check the delivered result

1. **Meaning:** verify claims, labels, connections, branches, and boundaries against evidence; confirm text and diagram agree.
2. **Rendering:** render and visually inspect output at intended reading size and embedding for label clipping, connector crossings, spacing, contrast, font fallback, narrow widths, and light/dark backgrounds when required.
3. **Use:** verify documented commands or actions within existing authorization when practical. For interactive docs, exercise navigation, keyboard access, and controls, and verify static exports separately. Keep essential meaning in accompanying text without relying on color or hover alone.
4. **Evidence:** distinguish source review, parser/renderer checks, visual inspection, and exercised actions; report unavailable checks and practical limits. A successful export does not prove readability or behavior.

Scale checks to the deliverable—a brief inline diagram needs a focused check, not a full test campaign. Invoke design, browser, or acceptance workflows only when materially involved; documentation grants no implementation, publication, or deployment authority.

## Preserve a maintainable deliverable

Keep editable source with the owning documentation. For generated exports, record the regeneration command plus relevant tool version, layout, theme, or font choices. Edit source rather than generated output that future renders will overwrite (handwritten SVG is itself source).

Deliver the requested artifact, a short text equivalent for any visual, and material evidence gaps. Keep project-specific architecture and private material in their authorized project, not in this reusable skill.
