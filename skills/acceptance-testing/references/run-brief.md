# Acceptance run brief

Use this as a compact configuration for a run, not a mandatory new project file or a form that delays obvious authorized work. Reuse current issue criteria and project guidance. Record only what materially affects acceptance. Unknown consequential details are gates, not permission to guess.

| Field | Run-specific details |
| --- | --- |
| Objective | Product outcome and users served |
| Owning scope | Repository/workspace, issue or equivalent task, current instructions and accepted design |
| Approved design, when applicable | Reference revision, screens and states, intended hierarchy, supported sizes and appearances, approved adaptations and independent visual reviewer |
| Candidate | Source revision; package, artifact or deployed test revision; installed/running version |
| Platforms | Required OS versions, architectures, devices, distributions, browser/viewports or other environment variants |
| Workflows | Primary end-to-end paths and required negative/recovery scenarios |
| Test inputs | Authorized synthetic/public-domain or otherwise permitted content; representative sizes and test accounts |
| State | Fresh start; existing user state; interrupted/partially completed state; supported upgrade; fixture and output isolation |
| Quality | Expected output, performance budgets or baselines, accessibility and UI expectations, integrations |
| Authority | Test-only or remediate; issue/branch/PR/merge/build/install/preview/cleanup permissions; explicit exclusions |
| Evidence | Approved evidence location, retention, redaction and checkpoint convention |
| Completion | Required checks/reviews, final qualification matrix, owner acceptance versus technical recommendation |

## Example invocation

> Use Acceptance Testing for the current application candidate. Exercise the primary workflow end to end on every required platform, including failure and recovery, with authorized fixtures. Use the existing issue and acceptance criteria. Correct actionable findings within current authority, verify each correction in the running product, and continue until the agreed criteria are met or further work is genuinely blocked. Leave a verified checkpoint if the run cannot finish in this session.

A request to assess a candidate without changes is also valid: use the same evidence standards, but report findings instead of implementing corrections.
