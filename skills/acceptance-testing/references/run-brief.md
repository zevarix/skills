# Acceptance run brief

Use this as a compact configuration for a multi-platform, stateful, campaign, or full acceptance run—not a mandatory new project file or a form that delays obvious authorized work. Reuse current issue criteria and project guidance. Record only what materially affects acceptance. Unknown consequential details are gates, not permission to guess.

| Field | Run-specific details |
| --- | --- |
| Objective | Product outcome and users served |
| Level and decision | Ticket closure, campaign closure, or explicitly requested full acceptance. Identify the request for any release qualification. |
| Change and risk | Affected behavior, shared state, handoffs, relevant regressions, and why the chosen workflows and platforms suffice |
| Prior proof | Links and exact builds, what remains valid and why, what changed and must be retested |
| Owning scope | Repository/workspace, issue or equivalent task, current instructions, existing project workflow/tracker/standards (e.g., Intake, Next, Focus, Reflection, Change Self-Review, RCS, or Superpowers when adopted), and accepted design |
| Approved design (if applicable) | Reference revision, screens and states, intended hierarchy, supported sizes and appearances, approved adaptations, and independent visual reviewer |
| Candidate | Source revision; package, artifact, or deployed test revision; installed/running version |
| Platforms | Required OS versions, architectures, devices, distributions, browser/viewports, or environment variants |
| Workflows | Primary end-to-end paths and required negative/recovery scenarios |
| Test inputs | Existing permitted datasets, isolation, representative sizes, test accounts, and restrictions on acquisition or synthetic data |
| State | Fresh start; existing user state; interrupted/partially completed state; supported upgrade; fixture and output isolation |
| Quality | Expected output, performance budgets or baselines, accessibility and UI expectations, integrations |
| Authority | Test-only or remediate; issue/branch/PR/merge/build/install/preview/cleanup permissions; explicit exclusions |
| Evidence | Approved evidence location, retention, redaction, and checkpoint convention |
| Completion | Required checks and reviews for this level, evidence to retain, cleanup, and separate owner decisions |

## Checkpoint fields (when execution pauses)

When execution, context, or tool limits interrupt a run, use the project's checkpoint convention (and Session Continuity where applicable) and read back the checkpoint before claiming it is saved: owning task; current ref/HEAD/PR; built and running artifacts per platform; local-only state; evidence and matrix status; unresolved findings; outstanding effects; retained runtime and rollback artifacts; remaining authority gates; and next concrete safe action.

## Example invocations

> Use Acceptance Testing for this group of tickets. Check each fix on its merged build before closing the ticket. Once they all pass, test the connected workflows together on the integrated build. Link earlier results that still apply, explain gaps, and recommend whether full acceptance should be scheduled. Stop after the campaign report.

**Worked campaign flow:** After separate fixes to import, filtering, and export, verify each fix on its merged build. At campaign close, import once, filter the results, and verify the exported files against that selection. If a later change alters the receipt format, recheck affected writers, readers, and recovery while retaining valid evidence for unrelated layout checks.

A test-only assessment request is equally valid: apply the same evidence standards and report findings without mutating code or state.
