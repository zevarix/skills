# Acceptance run brief

Use this as a compact configuration for a run, not a mandatory new project file or a form that delays obvious authorized work. Reuse current issue criteria and project guidance. Record only what materially affects acceptance. Unknown consequential details are gates, not permission to guess.

| Field | Run-specific details |
| --- | --- |
| Objective | Product outcome and users served |
| Level and decision | Ticket closure, campaign closure or explicitly requested full acceptance. Identify the request for any release qualification. |
| Change and risk | Affected behavior, shared state, handoffs, relevant regressions and why the chosen workflows and platforms suffice |
| Prior proof | Links and exact builds, what remains valid and why, what changed and must be retested |
| Owning scope | Repository/workspace, issue or equivalent task, current instructions and accepted design |
| Approved design, when applicable | Reference revision, screens and states, intended hierarchy, supported sizes and appearances, approved adaptations and independent visual reviewer |
| Candidate | Source revision; package, artifact or deployed test revision; installed/running version |
| Platforms | Required OS versions, architectures, devices, distributions, browser/viewports or other environment variants |
| Workflows | Primary end-to-end paths and required negative/recovery scenarios |
| Test inputs | Existing permitted datasets, isolation, representative sizes, test accounts and any restrictions on acquisition or synthetic data |
| State | Fresh start; existing user state; interrupted/partially completed state; supported upgrade; fixture and output isolation |
| Quality | Expected output, performance budgets or baselines, accessibility and UI expectations, integrations |
| Authority | Test-only or remediate; issue/branch/PR/merge/build/install/preview/cleanup permissions; explicit exclusions |
| Evidence | Approved evidence location, retention, redaction and checkpoint convention |
| Completion | Required checks and reviews for this level, evidence to retain, cleanup and any separate owner decisions |

## Example invocation

> Use Acceptance Testing for this group of tickets. Check each fix on its merged build before closing the ticket. Once they all pass, test the connected workflows together on the integrated build. Link earlier results that still apply, explain gaps and recommend whether full acceptance should be scheduled. Stop after the campaign report.

A request to assess a candidate without changes is also valid: use the same evidence standards, but report findings instead of implementing corrections.
